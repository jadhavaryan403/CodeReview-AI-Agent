import asyncio

from app.schemas_review import Finding
from app.services.redact import redact
from app.workflow.graph import build_graph


def test_redact():
    out = redact('password = "hunter2"\nx = 1')
    assert "hunter2" not in out and out.count("\n") == 1


def test_graph_scores_validated_findings():
    async def ask(agent, context):
        if agent != "bug":
            return []
        return [Finding(category="bug", severity="high", file_path="a.py",
                        start_line=2, end_line=2, title="Zero division",
                        description="b may be 0", suggestion="Check b",
                        original_code="return a / b")]

    state = asyncio.run(build_graph(ask).ainvoke({"title": "T", "files": [{
        "file_path": "a.py", "status": "added", "note": None,
        "source_code": "def f(a, b):\n    return a / b\n",
        "patch": "@@ -0,0 +1,2 @@\n+def f(a, b):\n+    return a / b"}]}))
    assert state["report"]["quality_score"] == 85
    assert "performance" not in state["report"]["agents"]
