from app import config
from app.services.github_service import GitHubError, GitHubService
from app.utils.files import skip_reason
from app.utils.github_url import parse_pr_url


def pr_details(owner: str, repo: str, pr: dict) -> dict:
    return {
        "title": pr["title"],
        "description": pr["body"] or "",
        "number": pr["number"],
        "author": (pr["user"] or {}).get("login", "unknown"),
        "repository": f"{owner}/{repo}",
        "base_branch": pr["base"]["ref"],
        "head_branch": pr["head"]["ref"],
        "status": "merged" if pr.get("merged") else pr["state"],
        "created_at": pr["created_at"],
        "changed_files": pr["changed_files"],
        "additions": pr["additions"],
        "deletions": pr["deletions"],
        "head_sha": pr["head"]["sha"],
    }


async def collect(github: GitHubService, url: str) -> tuple[dict, list[dict], bool]:
    """Fetch PR details and files, all pinned to one head commit."""
    owner, repo, number = parse_pr_url(url)
    pr = await github.get_pr(owner, repo, number)
    sha = pr["head"]["sha"]
    raw_files = await github.get_files(owner, repo, number)
    if (await github.get_pr(owner, repo, number))["head"]["sha"] != sha:
        raise GitHubError("The PR changed while being read. Retry.", 409)

    files, reviewed, partial = [], 0, len(raw_files) < pr["changed_files"]
    for raw in raw_files:
        path, status = raw["filename"], raw["status"]
        item = {"file_path": path, "status": status,
                "additions": raw["additions"], "deletions": raw["deletions"],
                "patch": raw.get("patch"), "source_code": None,
                "note": skip_reason(path)}
        if item["note"] is None:
            if reviewed >= config.MAX_FILES:
                item["note"], partial = "File limit reached", True
            else:
                reviewed += 1
                if status != "removed":
                    item["source_code"] = await github.get_content(
                        owner, repo, path, sha)
                if item["patch"] is None:
                    item["note"] = "No patch: file cannot be fully reviewed"
                    partial = True
        files.append(item)
    return pr_details(owner, repo, pr), files, partial
