import re

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database import get_db
from app.routes.reviews import find

router = APIRouter(prefix="/api/reviews", tags=["Diff"])


def original_source(source: str, patch: str) -> str:
    """Rebuild the base version by applying the patch in reverse."""
    new, out, pos, inside = source.split("\n"), [], 0, False
    for line in patch.split("\n"):
        hunk = re.match(r"^@@ -\S+ \+(\d+)(?:,(\d+))? @@", line)
        if hunk:
            start = int(hunk[1]) - (0 if hunk[2] == "0" else 1)
            out += new[pos:start]
            pos, inside = start, True
        elif inside and line.startswith("-"):
            out.append(line[1:])
        elif inside and line.startswith("+"):
            pos += 1
        elif inside and line.startswith(" "):
            out.append(line[1:])
            pos += 1
    return "\n".join(out + new[pos:])


@router.get("/{review_id}/diffs")
def diffs(review_id: int, db: Session = Depends(get_db)):
    review = find(review_id, db)
    files = []
    for f in review.files:
        if not f.patch:
            continue
        modified = f.source_code or ""
        files.append({"path": f.file_path, "modified": modified,
                      "original": original_source(modified, f.patch)
                      if f.source_code is not None or f.status == "removed" else "",
                      "available": f.source_code is not None or f.status == "removed"})
    pr = {key: getattr(review, key) for key in (
        "pr_title", "pr_description", "author", "base_branch", "head_branch",
        "head_sha", "pr_url")}
    return {"pr": pr, "files": files}
