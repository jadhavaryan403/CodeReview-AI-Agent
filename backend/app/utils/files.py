from pathlib import PurePosixPath

SKIP_DIRS = {"node_modules", "venv", ".venv", "env", "site-packages",
             "__pycache__", "dist", "build", "vendor"}
GENERATED = ("_pb2.py", "_pb2_grpc.py", ".min.py")


def skip_reason(path: str) -> str | None:
    """Return why a file is not reviewed, or None if it is reviewable."""
    if not path.endswith(".py"):
        return "Unsupported file type"
    if SKIP_DIRS & set(PurePosixPath(path).parts[:-1]):
        return "Dependency or build directory"
    if path.endswith(GENERATED):
        return "Generated or minified file"
    return None
