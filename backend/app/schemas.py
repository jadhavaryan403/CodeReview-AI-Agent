from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class PRRequest(BaseModel):
    pr_url: str = Field(max_length=300)


class FileOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    file_path: str
    status: str
    additions: int
    deletions: int
    patch: str | None
    note: str | None


class ReviewOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    repository_owner: str
    repository_name: str
    pr_number: int
    pr_url: str
    pr_title: str
    author: str
    head_sha: str
    status: str
    created_at: datetime
