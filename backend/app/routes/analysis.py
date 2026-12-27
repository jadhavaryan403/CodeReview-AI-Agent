import json

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import ReviewReport
from app.routes.reviews import find
from app.services.llm_service import make_ask
from app.workflow.graph import build_graph

router = APIRouter(prefix="/api/reviews", tags=["AI review"])


@router.post("/{review_id}/analyze")
async def analyze_review(review_id: int, db: Session = Depends(get_db)):
    review = find(review_id, db)
    files = [{key: getattr(f, key) for key in
              ("file_path", "status", "patch", "source_code", "note")}
             for f in review.files]
    state = await build_graph(make_ask()).ainvoke(
        {"title": review.pr_title, "files": files})
    result = state["report"]
    db.merge(ReviewReport(review_id=review_id, data=json.dumps(result)))
    review.status = "partial" if result["partial"] else "completed"
    db.commit()
    return result


@router.get("/{review_id}/issues")
def issues(review_id: int, db: Session = Depends(get_db)):
    find(review_id, db)
    saved = db.get(ReviewReport, review_id)
    if saved is None:
        raise HTTPException(404, "This review has not been analyzed yet")
    return json.loads(saved.data)["issues"]
