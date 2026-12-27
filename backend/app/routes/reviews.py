from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import ChangedFile, Review
from app.schemas import FileOut, PRRequest, ReviewOut
from app.services.github_service import GitHubService, get_github
from app.services.review_service import collect
from app.utils.github_url import parse_pr_url

router = APIRouter(prefix="/api/reviews", tags=["Reviews"])


def find(review_id: int, db: Session) -> Review:
    review = db.get(Review, review_id)
    if review is None:
        raise HTTPException(404, "Review not found")
    return review


@router.post("", response_model=ReviewOut, status_code=201)
async def create(body: PRRequest, db: Session = Depends(get_db),
                 github: GitHubService = Depends(get_github)):
    owner, repo, number = parse_pr_url(body.pr_url)
    head = (await github.get_pr(owner, repo, number))["head"]["sha"]
    cached = db.scalar(select(Review).where(
        Review.repository_owner == owner, Review.repository_name == repo,
        Review.pr_number == number, Review.head_sha == head))
    if cached:
        return cached
    pr, files, partial = await collect(github, body.pr_url)
    review = Review(
        repository_owner=owner, repository_name=repo, pr_number=number,
        pr_url=body.pr_url.strip(), pr_title=pr["title"],
        pr_description=pr["description"], author=pr["author"],
        base_branch=pr["base_branch"], head_branch=pr["head_branch"],
        head_sha=pr["head_sha"],
        status="fetched_partial" if partial else "fetched",
        files=[ChangedFile(**item) for item in files])
    db.add(review)
    db.commit()
    return review


@router.get("", response_model=list[ReviewOut])
def list_reviews(db: Session = Depends(get_db)):
    return db.scalars(select(Review).order_by(Review.id.desc())).all()


@router.get("/{review_id}", response_model=ReviewOut)
def get_review(review_id: int, db: Session = Depends(get_db)):
    return find(review_id, db)


@router.get("/{review_id}/files", response_model=list[FileOut])
def get_files(review_id: int, db: Session = Depends(get_db)):
    return find(review_id, db).files


@router.delete("/{review_id}", status_code=204)
def delete(review_id: int, db: Session = Depends(get_db)):
    db.delete(find(review_id, db))
    db.commit()
