import re

PATTERNS = [
    re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----.*?(-----END [A-Z ]*PRIVATE KEY-----|\Z)", re.S),
    re.compile(r"\b(?:gh[pousr]_\w{20,}|github_pat_\w{20,}|gsk_\w{20,}|sk-[\w-]{20,}|AKIA[0-9A-Z]{16})"),
    re.compile(r"(?i)(?<=://)[^/\s:@]+:[^/\s@]+(?=@)"),
    re.compile(r"""(?i)(?:password|passwd|secret|token|api_?key)\w*["']?\s*[:=]\s*[rbf]?(["'])(?:(?!\1).)+\1"""),
]


def redact(text: str) -> str:
    """Mask likely secrets while keeping line numbers unchanged."""
    for pattern in PATTERNS:
        text = pattern.sub(lambda m: "[REDACTED]" + "\n" * m[0].count("\n"), text)
    return text
