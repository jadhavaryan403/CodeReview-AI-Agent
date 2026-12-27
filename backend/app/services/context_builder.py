import ast

from app import config
from app.services.redact import redact


def build_context(source: str, changed: list[int]) -> tuple[str, bool]:
    """Numbered imports and changed blocks. Returns (text, truncated)."""
    safe = redact(source).split("\n")
    wanted = set(range(1, len(safe) + 1))
    if len("\n".join(safe)) > config.MAX_CONTEXT_CHARS // 2:
        wanted = {n for c in changed for n in range(c - 10, c + 11)}
        try:
            for node in ast.walk(ast.parse(source)):
                if isinstance(node, (ast.Import, ast.ImportFrom)):
                    wanted.update(range(node.lineno, node.end_lineno + 1))
                elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                    span = range(node.lineno, node.end_lineno + 1)
                    if any(c in span for c in changed):
                        if isinstance(node, ast.ClassDef):
                            wanted.add(node.lineno)
                        else:
                            wanted.update(span)
        except SyntaxError:
            pass
    text = "\n".join(f"{n}: {safe[n - 1]}" for n in sorted(wanted)
                     if 0 < n <= len(safe))
    return text[:config.MAX_CONTEXT_CHARS], len(text) > config.MAX_CONTEXT_CHARS
