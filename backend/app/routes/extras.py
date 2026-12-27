import json
from collections import Counter

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from app import config
from app.database import get_db
from app.models import PublishedIssue, PublishedReview, Review, ReviewReport
from app.routes.reviews import find
from app.services.github_service import GitHubError, GitHubService, get_github
from app.utils.diff import parse_patch

router = APIRouter(prefix="/api", tags=["Publishing and analytics"])


class Comment(BaseModel):
    index: int = Field(ge=0)
    body: str = Field(min_length=1, max_length=5000)


class PublishRequest(BaseModel):
    summary: str = Field(min_length=1, max_length=5000)
    comments: list[Comment] = Field(default_factory=list)
    confirm: bool


def load(review_id: int, db: Session) -> dict:
    saved = db.get(ReviewReport, review_id)
    if saved is None:
        raise HTTPException(404, "This review has not been analyzed yet")
    return json.loads(saved.data)


@router.get("/reviews/{review_id}/report")
def report(review_id: int, db: Session = Depends(get_db)):
    find(review_id, db)
    return load(review_id, db)


@router.post("/reviews/{review_id}/publish")
async def publish(review_id: int, body: PublishRequest,
                  db: Session = Depends(get_db),
                  github: GitHubService = Depends(get_github)):
    review = find(review_id, db)
    issues = load(review_id, db)["issues"]
    if not body.confirm:
        raise HTTPException(400, "Publishing needs explicit confirmation")
    if not config.GITHUB_TOKEN:
        raise HTTPException(400, "Set GITHUB_TOKEN to publish")
    published = db.get(PublishedReview, review_id)
    published_indexes = set(db.scalars(select(PublishedIssue.issue_index).where(
        PublishedIssue.review_id == review_id)).all())
    owner, repo = review.repository_owner, review.repository_name
    pr = await github.get_pr(owner, repo, review.pr_number)
    if pr["head"]["sha"] != review.head_sha:
        raise HTTPException(409, "The PR has new commits. Run a fresh review.")
    valid = {f.file_path: set(parse_patch(f.patch or "")["added"])
             for f in review.files}
    comments, extra = [], []
    selected_indexes = set()
    for chosen in body.comments:
        if chosen.index >= len(issues):
            raise HTTPException(422, "Unknown issue")
        if chosen.index in published_indexes:
            continue
        if chosen.index in selected_indexes:
            continue
        selected_indexes.add(chosen.index)
        issue = issues[chosen.index]
        path, line = issue["file_path"], issue["start_line"]
        if line in valid.get(path, set()):
            comments.append({"path": path, "line": line, "side": "RIGHT",
                             "body": chosen.body})
        else:
            extra.append(f"- {path}:{line} {chosen.body}")
    if not selected_indexes:
        raise HTTPException(409, "All selected findings have already been published")
    result = await github.create_review(owner, repo, review.pr_number, {
        "commit_id": review.head_sha, "event": "COMMENT",
        "body": "\n".join([body.summary, *extra]), "comments": comments})
    if published is None:
        published = PublishedReview(review_id=review_id,
                                    github_review_id=str(result["id"]))
        db.add(published)
    else:
        published.github_review_id = str(result["id"])
    db.add_all(PublishedIssue(review_id=review_id, issue_index=index)
               for index in selected_indexes)
    db.commit()
    return {"github_review_id": result["id"]}


@router.get("/analytics/dashboard")
def dashboard(db: Session = Depends(get_db)):
    reports = [json.loads(r.data) for r in db.scalars(
        select(ReviewReport).order_by(ReviewReport.review_id))]
    issues = [i for r in reports for i in r["issues"]]
    scores = [r["quality_score"] for r in reports
              if r["quality_score"] is not None]
    return {
        "total_reviews": len(db.scalars(select(Review.id)).all()),
        "total_issues": len(issues),
        "serious": sum(i["severity"] in ("critical", "high") for i in issues),
        "average_score": round(sum(scores) / len(scores)) if scores else None,
        "by_category": Counter(i["category"] for i in issues),
        "by_severity": Counter(i["severity"] for i in issues),
        "trend": scores[-20:]}
