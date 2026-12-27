from typing import Literal

from pydantic import BaseModel, Field


class Finding(BaseModel):
    category: Literal["bug", "security", "performance", "quality", "documentation"]
    severity: Literal["critical", "high", "medium", "low", "info"]
    file_path: str
    start_line: int = Field(ge=1)
    end_line: int = Field(ge=1)
    title: str
    description: str = Field(description="Explanation with evidence and assumptions")
    suggestion: str
    original_code: str = Field(description="Exact line copied from the code")
    suggested_code: str = ""


class Findings(BaseModel):
    findings: list[Finding] = []
