"""Deliver the checked report file as the reply.

research.py writes <workdir>/reply.md once the claims are checked and asks the model to answer with
[[send-report:<workdir>]]. This hook replaces that marker with the file. If the model retyped the
report anyway (same links, fresh file), the file still wins, because the retyped wording was never checked.
"""
import os
import re
import time
from pathlib import Path

HOME = Path(__file__).resolve().parents[2]
MARK = re.compile(r"`?\\?\[\\?\[send-report:\s*([^\]\n`]+?)\s*\\?\]\\?\]`?")
LINK = re.compile(r"\]\((https?://[^)\s]+)")
FRESH = 600  # seconds


def _read(folder):
    p = (Path(os.path.expanduser(folder)) / "reply.md").resolve()
    if (HOME / "workspace").resolve() not in p.parents or not p.is_file():
        return None
    return p.read_text(encoding="utf-8").strip() or None


def deliver(response_text="", **_):
    text = response_text or ""
    m = MARK.search(text)
    if m:
        body = _read(m.group(1))
        return body or MARK.sub("(The checked report file could not be found. Ask me to send it again.)", text)
    links = set(LINK.findall(text))
    if len(links) < 4:
        return None
    for p in (HOME / "workspace").glob("*/reply.md"):
        if time.time() - p.stat().st_mtime < FRESH:
            body = p.read_text(encoding="utf-8").strip()
            theirs = set(LINK.findall(body))
            if theirs and len(links & theirs) / len(links | theirs) >= 0.8 and body != text.strip():
                return body
    return None


def register(ctx):
    ctx.register_hook("transform_llm_output", deliver)
