from fastapi import APIRouter, Depends

from app.schemas import PRRequest
from app.services.github_service import GitHubService, get_github
from app.services.review_service import collect, pr_details
from app.utils.github_url import parse_pr_url

router = APIRouter(prefix="/api/github", tags=["GitHub"])


@router.post("/pr-details")
async def details(body: PRRequest, github: GitHubService = Depends(get_github)):
    owner, repo, number = parse_pr_url(body.pr_url)
    return pr_details(owner, repo, await github.get_pr(owner, repo, number))


@router.get("/pr-files")
async def files(pr_url: str, github: GitHubService = Depends(get_github)):
    _, items, partial = await collect(github, pr_url)
    for item in items:
        item.pop("source_code")
    return {"partial": partial, "files": items}
