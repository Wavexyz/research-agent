"""What differs between the tools this skill runs in: web access, and asking a second model.

host.txt next to this file names the tool (hermes, claude-code, codex, antigravity).
Hermes: its own web tools and the `hermes` command. Elsewhere: Parallel's public MCP endpoint over HTTP
(free, no account, hourly limit) and the claude, codex or agy command. A Parallel key lifts the limit: put it in
PARALLEL_API_KEY or ~/.config/research-agent/parallel_api_key. At the limit, pages are loaded directly instead.
"""

from __future__ import annotations

import html.parser
import json
import os
import re
import shutil
import subprocess
import tempfile
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

_f = Path(__file__).resolve().with_name("host.txt")
HOST = _f.read_text(encoding="utf-8").strip() if _f.is_file() else "hermes"
URL = "https://mcp.parallel.ai/mcp"
AGENT = "research-agent/2.1 (+https://github.com/Wavexyz/research-agent)"


class Limit(RuntimeError):
    """Parallel's free hourly allowance is used up."""


def _key() -> str:
    f = Path.home() / ".config/research-agent/parallel_api_key"
    return os.environ.get("PARALLEL_API_KEY", "") or (f.read_text().strip() if f.is_file() else "")


def _call(tool: str, args: dict, timeout: int = 60) -> dict:
    body = {"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": {"name": tool, "arguments": args}}
    head = {"Content-Type": "application/json", "Accept": "application/json, text/event-stream",
            "User-Agent": AGENT}
    if _key():
        head["Authorization"] = "Bearer " + _key()
    for attempt in range(4):
        try:
            with urllib.request.urlopen(urllib.request.Request(URL, json.dumps(body).encode(), head), timeout=timeout) as r:
                raw = r.read().decode("utf-8", "replace")
            break
        except urllib.error.HTTPError as e:
            if e.code == 429 and int(e.headers.get("Retry-After") or 0) > 20:
                raise Limit("Parallel's free hourly limit is used up") from e
            if e.code not in (429, 500, 502, 503, 504) or attempt == 3:
                raise RuntimeError(f"HTTP {e.code}: {e.read().decode('utf-8', 'replace')[:150]}") from e
            time.sleep(2 * (attempt + 1))
        except urllib.error.URLError as e:
            raise RuntimeError(f"no internet access from this command ({e.reason})") from e
    msgs = [json.loads(ln[5:]) for ln in raw.splitlines() if ln.startswith("data:")] or [json.loads(raw)]
    msg = next((m for m in msgs if "result" in m or "error" in m), {})
    if "error" in msg:
        raise RuntimeError(str(msg["error"].get("message", msg["error"]))[:200])
    res = msg.get("result", {})
    text = "".join(c.get("text", "") for c in res.get("content", []))
    if res.get("isError"):
        raise RuntimeError(text[:200])
    return res.get("structuredContent") or json.loads(text)


def web_search(q: str, limit: int = 8) -> dict:
    if HOST == "hermes":
        from hermes_tools import web_search as native
        return native(q, limit=limit)
    out = _call("web_search", {"objective": q[:200], "search_queries": [q]})
    return {"data": {"web": [{"url": r["url"], "title": r.get("title") or "", "description": " ".join(r.get("excerpts") or [])[:600]}
                             for r in out.get("results", [])[:limit]]}}


def web_extract(urls: list[str], char_limit: int = 400_000) -> dict:
    if HOST == "hermes":
        from hermes_tools import web_extract as native
        return native(urls, char_limit=char_limit)
    try:
        out = _call("web_fetch", {"urls": urls, "full_content": True})
    except Limit:
        with ThreadPoolExecutor(8) as ex:
            return {"results": list(ex.map(_direct, urls))}
    rows = [{"url": r["url"], "title": r.get("title") or "",
             "content": (r.get("full_content") or "\n\n".join(r.get("excerpts") or []))[:char_limit]} for r in out.get("results", [])]
    rows += [{"url": e.get("url", ""), "error": f"{e.get('error_type')} {e.get('http_status_code') or ''}".strip()}
             for e in out.get("errors") or []]
    return {"results": rows}


class _Text(html.parser.HTMLParser):
    """Readable text of a page: no scripts, one line per block, table cells split by |."""
    SKIP = {"script", "style", "noscript", "svg", "template", "iframe"}
    BLOCK = {"p", "div", "li", "tr", "br", "h1", "h2", "h3", "h4", "h5", "section", "article", "dt", "dd", "table", "ul", "ol"}

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.out, self.skip, self.title, self.in_title = [], 0, "", False

    def handle_starttag(self, tag, attrs):
        self.skip += tag in self.SKIP
        self.in_title = tag == "title"
        if tag in self.BLOCK:
            self.out.append("\n")
        elif tag in ("td", "th"):
            self.out.append(" | ")

    def handle_endtag(self, tag):
        self.skip = max(0, self.skip - (tag in self.SKIP))
        self.in_title = False
        if tag in self.BLOCK:
            self.out.append("\n")

    def handle_data(self, data):
        if self.in_title:
            self.title += data
        elif not self.skip:
            self.out.append(data)


def _direct(url: str) -> dict:
    try:
        req = urllib.request.Request(url, headers={"User-Agent": f"Mozilla/5.0 (compatible; {AGENT})", "Accept": "text/html,text/plain"})
        with urllib.request.urlopen(req, timeout=20) as r:
            if not re.search(r"text|json|xml", r.headers.get("Content-Type", "text")):
                return {"url": url, "error": "not a text page (PDF or file)"}
            raw = r.read(3_000_000).decode(r.headers.get_content_charset() or "utf-8", "replace")
    except Exception as e:  # noqa: BLE001 - one bad page must not lose the rest
        return {"url": url, "error": str(e)[:100]}
    p = _Text()
    p.feed(raw)
    text = re.sub(r"\n\s*\n+", "\n\n", re.sub(r"[ \t\xa0]+", " ", "".join(p.out))).strip()
    return {"url": url, "title": p.title.strip(), "content": text}


# (command, model); "" is that tool's default model. Same maker as the author goes last.
CLIS = [("claude", "sonnet"), ("codex", ""), ("agy", "gemini-4-neon-low"), ("agy", "")]
MAKER = {"claude": "anthropic", "codex": "openai", "agy": "google"}


def _which(cmd: str) -> str | None:
    extra = [str(Path.home() / ".local/bin"), "/opt/homebrew/bin", "/usr/local/bin"]   # apps start with a short PATH
    return shutil.which(cmd, path=os.pathsep.join([os.environ.get("PATH", ""), *extra]))


def checkers(author: str) -> list[tuple[str, str]]:
    only = os.environ.get("RESEARCH_AGENT_CHECKER", "")      # e.g. "claude" or "codex,agy"
    have = [c for c in CLIS if _which(c[0]) and (not only or c[0] in only.split(","))]
    return sorted(have, key=lambda c: MAKER[c[0]] == author)


def ask_cli(cmd: str, model: str, prompt: str, timeout: int) -> str:
    """One question to another AI tool, without its tools, plugins or project files."""
    exe = _which(cmd) or cmd
    env = {k: v for k, v in os.environ.items() if not k.startswith(("CLAUDECODE", "CLAUDE_CODE_", "CODEX_", "ANTIGRAVITY_"))
           or k in ("CODEX_HOME", "CODEX_API_KEY", "CLAUDE_CODE_OAUTH_TOKEN")}
    with tempfile.TemporaryDirectory() as tmp:      # an empty folder: nothing of the user's project is in view
        out = Path(tmp) / "out.txt"
        if cmd == "claude":
            argv = [exe, "-p", "--model", model or "sonnet", "--effort", "low", "--tools", "", "--strict-mcp-config",
                    "--setting-sources", "", "--disable-slash-commands", "--no-session-persistence"]
        elif cmd == "codex":
            argv = [exe, "exec", "--skip-git-repo-check", "--ephemeral", "--ignore-user-config", "-s", "read-only",
                    "-c", "model_reasoning_effort=low", *(["-m", model] if model else []), "-o", str(out), "-"]
        else:
            argv = [exe, "--mode", "plan", "--sandbox", "--disable-slash-commands", *(["--model", model] if model else []), "-p", prompt]
        p = subprocess.run(argv, input=None if cmd == "agy" else prompt, stdin=subprocess.DEVNULL if cmd == "agy" else None,
                           capture_output=True, text=True, timeout=timeout, cwd=tmp, env=env)
        text = out.read_text(encoding="utf-8") if out.is_file() else p.stdout
        if "{" not in text:
            raise ValueError((text or p.stderr or f"exit {p.returncode}").strip()[-200:])
        return text
