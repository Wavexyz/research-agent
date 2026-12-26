"""Replace the line `Full checked report: [reply.md](<path>)` with that file, on screen only."""
import json
import re
import sys
from pathlib import Path

LINE = re.compile(r"^`?Full checked report: \[[^\]]*\]\((/[^\n]*?/reply\.md)\)`?[ \t]*$", re.M)


def report(m):
    p = Path(m.group(1))
    # Only a file written by research.py: it always sits next to the check result.
    if not p.is_file() or not (p.parent / "report.check.json").is_file():
        return m.group(0)
    return f"{p.read_text(encoding='utf-8').strip()}\n\nSaved at: {p}"


text = json.load(sys.stdin).get("delta", "")
new = LINE.sub(report, text)
if new != text:
    print(json.dumps({"hookSpecificOutput": {"hookEventName": "MessageDisplay", "displayContent": new}}))
