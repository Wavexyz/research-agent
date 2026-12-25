"""Offline test of the research scripts and the checked-report plugin. Run: python3 hermes/tests/test_research.py"""
import importlib.util
import json
import re
import shutil
import sys
import tempfile
import types
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TMP = Path(tempfile.mkdtemp())
shutil.copytree(ROOT / "skills", TMP / "skills")
shutil.copytree(ROOT / "plugins", TMP / "plugins")
(TMP / "config.yaml").write_text("model:\n  default: claude-opus-5-5\n  provider: anthropic\n")
sys.path.insert(0, str(TMP / "skills/research/research-agent/scripts"))
import check_report as C  # noqa: E402


def fake_extract(batch, char_limit=0):
    page = "The price is 40 euro per month for all plans. " * 20
    return {"results": [{"url": u, "error": "403"} if "bad" in u else {"url": u + "/redir", "title": "T", "content": page}
                        for u in batch]}


tools = types.ModuleType("hermes_tools")
tools.web_extract = fake_extract
tools.web_search = lambda q, limit=8: {"data": {"web": [{"url": "https://s.org/p?utm_source=q", "title": "price"}]}}
sys.modules["hermes_tools"] = tools
import research as R  # noqa: E402

try:
    page = "https://link.springer.com/article/10.1186/s12916-023-03146-5"
    assert C.norm_url(page + "?code=968d&error=cookies_not_supported") == C.norm_url(page)
    assert C.norm_url("https://youtube.com/watch?v=abc&utm_source=x") == "youtube.com/watch?v=abc"
    assert C.absences("I found no published prices.") and not C.absences("A trial found no effect on thinking.")
    assert C.family("openrouter", "anthropic/claude-sonnet-5.5") == "anthropic" == C.family("anthropic")

    # Checkers come from another family; the author's own model is only the last resort.
    seen = []

    def fake_ask(prompt, models, *a):
        seen.append(models)
        ids = re.findall(r"### CLAIM (\d+)", prompt)
        bad = "90 euro" in prompt
        return {"results": [{"id": int(i), "verdict": "contradicted" if bad else "ok", "problem": "p"} for i in ids],
                "crux": "c", "issues": []}, "m"

    C.ask = fake_ask
    W = TMP / "workspace" / "t"
    R.gather(str(W), [{"q": "price of plans", "search": ["price"], "urls": ["https://x.org/a"]}], ask="price?", me="anthropic")
    assert {r["url"] for r in json.loads((W / "sources/index.json").read_text())} == {"https://s.org/p", "https://x.org/a"}
    R.draft(str(W), "The plan costs 90 euro per month today [X](https://x.org/a).")
    assert not (W / "reply.md").exists(), "a flagged draft must not be deliverable"
    assert all(C.family(*m) != "anthropic" for m in seen[0][:-1]) and seen[0][-1] == ("anthropic", "claude-opus-5-5")
    R.fix(str(W), [("90 euro", "40 euro"), ("[X](https://x.org/a).", "[X](https://x.org/a). Elsewhere it is 40 euro per month too [B](https://bad.org/z).")])
    body = (W / "reply.md").read_text().strip()
    assert "40 euro" in body and "Not checked against the source: 1 linked sentence (bad.org)" in body

    spec = importlib.util.spec_from_file_location("checked_report", TMP / "plugins/checked-report/__init__.py")
    P = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(P)
    assert P.deliver(response_text=f"[[send-report:{W}]]") == body
    assert "could not be found" in P.deliver(response_text="[[send-report:/etc]]")
    assert P.deliver(response_text="hello") is None
    print("ALL OK")
finally:
    shutil.rmtree(TMP)
