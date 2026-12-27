import re

PATTERN = re.compile(
    r"https://github\.com/([A-Za-z0-9-]{1,39})/([A-Za-z0-9._-]{1,100})"
    r"/pull/([1-9][0-9]{0,9})/?")


def parse_pr_url(url: str) -> tuple[str, str, int]:
    match = PATTERN.fullmatch(url.strip())
    if not match or match[2] in {".", ".."}:
        raise ValueError("Use a URL like https://github.com/owner/repo/pull/12")
    return match[1], match[2], int(match[3])
