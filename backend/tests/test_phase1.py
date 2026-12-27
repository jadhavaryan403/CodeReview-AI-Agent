import asyncio
import json

import httpx
import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from app import config
from app.database import Base, get_db, make_engine
from app.main import app
from app.models import ChangedFile, PublishedIssue, PublishedReview, Review, ReviewReport
from app.routes.auth import current_user
from app.services.github_service import GitHubError, GitHubService, get_github
from app.utils.diff import parse_patch
from app.utils.files import skip_reason
from app.utils.github_url import parse_pr_url

URL = "https://github.com/octo/demo/pull/3"
PR = {"title": "T", "body": None, "number": 3, "user": {"login": "a"},
      "base": {"ref": "main"}, "head": {"ref": "f", "sha": "abc"},
      "state": "open", "created_at": "2026-01-01T00:00:00Z",
      "changed_files": 1, "additions": 1, "deletions": 1}


def handler(request):
    path = request.url.path
    if path.endswith("/files"):
        return httpx.Response(200, json=[{
            "filename": "a.py", "status": "modified", "additions": 1,
            "deletions": 1, "patch": "@@ -1 +1 @@\n-x=1\n+x=2"}])
    if "/contents/" in path:
        return httpx.Response(200, text="x=2\n")
    return httpx.Response(200, json=PR)


def test_url():
    assert parse_pr_url(URL) == ("octo", "demo", 3)
    for bad in ("https://evil.com/a/b/pull/1", "https://github.com/a/../pull/1"):
        with pytest.raises(ValueError):
            parse_pr_url(bad)


def test_filter_and_diff():
    assert skip_reason("app/a.py") is None
    assert skip_reason("venv/a.py") and skip_reason("a.png")
    lines = parse_patch("@@ -4,2 +4,2 @@\n same\n-old\n+new")
    assert lines == {"added": [5], "removed": [5], "context": [4]}


def test_rate_limit():
    service = GitHubService(httpx.MockTransport(lambda _: httpx.Response(429)))
    with pytest.raises(GitHubError) as info:
        asyncio.run(service.get_pr("a", "b", 1))
    assert info.value.status_code == 429


def test_review_lifecycle():
    engine = make_engine("sqlite://", poolclass=StaticPool)
    Base.metadata.create_all(engine)

    def db():
        with Session(engine) as session:
            yield session

    app.dependency_overrides[get_db] = db
    app.dependency_overrides[current_user] = lambda: None
    app.dependency_overrides[get_github] = lambda: GitHubService(
        httpx.MockTransport(handler))
    client = TestClient(app)
    created = client.post("/api/reviews", json={"pr_url": URL})
    assert created.status_code == 201
    review = f"/api/reviews/{created.json()['id']}"
    assert client.get(f"{review}/files").json()[0]["file_path"] == "a.py"
    assert client.delete(review).status_code == 204
    assert client.get(review).status_code == 404
    app.dependency_overrides.clear()


def test_publish_additional_selected_findings():
    engine = make_engine("sqlite://", poolclass=StaticPool)
    Base.metadata.create_all(engine)
    published_payloads = []

    def db():
        with Session(engine) as session:
            yield session

    def github_handler(request):
        if request.method == "POST":
            published_payloads.append(json.loads(request.content))
            return httpx.Response(200, json={"id": len(published_payloads)})
        return httpx.Response(200, json=PR)

    with Session(engine) as session:
        review = Review(
            repository_owner="octo", repository_name="demo", pr_number=3,
            pr_url=URL, pr_title="T", pr_description="", author="a",
            base_branch="main", head_branch="f", head_sha="abc",
            status="completed", files=[ChangedFile(
                file_path="a.py", status="modified", additions=2, deletions=0,
                patch="@@ -1,1 +1,4 @@\n x=1\n+x=2\n+x=3\n+x=4",
                source_code="x=4", note=None)])
        report = ReviewReport(review_id=1, data=json.dumps({
            "issues": [
                {"file_path": "a.py", "start_line": 2},
                {"file_path": "a.py", "start_line": 3},
                {"file_path": "a.py", "start_line": 4},
            ]}))
        session.add(review)
        session.flush()
        report.review_id = review.id
        session.add(report)
        session.commit()
        review_id = review.id

    app.dependency_overrides[get_db] = db
    app.dependency_overrides[current_user] = lambda: None
    app.dependency_overrides[get_github] = lambda: GitHubService(
        httpx.MockTransport(github_handler))
    old_token = config.GITHUB_TOKEN
    config.GITHUB_TOKEN = "test-token"
    try:
        client = TestClient(app)
        endpoint = f"/api/reviews/{review_id}/publish"
        first = client.post(endpoint, json={
            "summary": "First finding", "confirm": True,
            "comments": [{"index": 0, "body": "First comment"}],
        })
        second = client.post(endpoint, json={
            "summary": "More findings", "confirm": True,
            "comments": [
                {"index": 0, "body": "First comment again"},
                {"index": 1, "body": "Second comment"},
                {"index": 2, "body": "Third comment"},
            ],
        })
        duplicate = client.post(endpoint, json={
            "summary": "Already published", "confirm": True,
            "comments": [{"index": 0, "body": "Duplicate comment"}],
        })
        assert first.status_code == 200
        assert second.status_code == 200
        assert duplicate.status_code == 409
        assert len(published_payloads) == 2
        assert [comment["line"] for comment in published_payloads[1]["comments"]] == [3, 4]
        with Session(engine) as session:
            saved = session.get(PublishedReview, review_id)
            assert saved.github_review_id == "2"
            assert session.query(PublishedIssue.issue_index).filter_by(
                review_id=review_id).count() == 3
    finally:
        config.GITHUB_TOKEN = old_token
        app.dependency_overrides.clear()
