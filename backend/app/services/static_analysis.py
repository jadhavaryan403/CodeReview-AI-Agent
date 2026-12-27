import ast
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path


def _run(args: list[str]):
    result = subprocess.run([sys.executable, "-m", *args], capture_output=True,
                            text=True, timeout=30)
    return json.loads(result.stdout)


def has_nested_loop(source: str) -> bool:
    loops = (ast.For, ast.While, ast.AsyncFor)
    try:
        tree = ast.parse(source)
    except SyntaxError:
        return False
    return any(isinstance(inner, loops) and inner is not outer
               for outer in ast.walk(tree) if isinstance(outer, loops)
               for inner in ast.walk(outer))


def analyze(path: str, source: str, added: list[int]) -> list[dict]:
    """Run Ruff and Bandit (no code execution), keeping changed lines only."""
    with tempfile.TemporaryDirectory() as folder:
        file = Path(folder, "target.py")
        file.write_text(source, encoding="utf-8")
        ruff = _run(["ruff", "check", "--isolated", "--no-cache",
                     "--output-format=json", str(file)])
        bandit = _run(["bandit", "-q", "-f", "json", str(file)])
    found = [("quality", "low", r["location"]["row"], r["code"] or "syntax",
              r["message"]) for r in ruff]
    found += [("security", r["issue_severity"].lower(), r["line_number"],
               r["test_id"], re.sub(r"'[^']*'", "'...'", r["issue_text"]))
              for r in bandit["results"]]
    return [{"category": c, "severity": s, "file_path": path, "start_line": n,
             "end_line": n, "title": f"{code}: {msg}"[:120], "description": msg,
             "suggestion": "Review this line.", "original_code": "",
             "suggested_code": "", "source": "static",
             "validation_status": "validated"}
            for c, s, n, code, msg in found if n in added]
