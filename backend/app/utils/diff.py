import re

HUNK = re.compile(r"^@@ -(\d+)(?:,\d+)? \+(\d+)(?:,\d+)? @@")


def parse_patch(patch: str) -> dict[str, list[int]]:
    """Map a GitHub patch to original file line numbers."""
    result = {"added": [], "removed": [], "context": []}
    old = new = None
    for line in patch.split("\n"):
        if match := HUNK.match(line):
            old, new = int(match[1]), int(match[2])
        elif old is None or not line or line.startswith("\\"):
            continue
        elif line[0] == "+":
            result["added"].append(new)
            new += 1
        elif line[0] == "-":
            result["removed"].append(old)
            old += 1
        else:
            result["context"].append(new)
            old += 1
            new += 1
    return result
