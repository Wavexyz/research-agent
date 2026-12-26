"""Offline test of the command line used by Claude Code, Codex and Antigravity. Run: python3 hermes/tests/test_cli.py"""
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SCRIPTS = ROOT / "claude-code/skills/research-agent/scripts"
sys.path.insert(0, str(SCRIPTS))
import backend  # noqa: E402
import research as R  # noqa: E402

assert backend.HOST == "claude-code"
ask, me, qs = R._parse_gather("ASK: one\ntwo\nME: OpenAI\nQ: What?\nS: a b\nU: https://x.y/z\nQ: no searches\n")
assert (ask, me, qs) == ("one\ntwo", "openai", [{"q": "What?", "search": ["a b"], "urls": ["https://x.y/z"]}])
assert R._parse_fix('<<<<\nold {"a"}\nl2\n====\nnew\n>>>>\n<<<<\ncut\n====\n>>>>\nKEEP: The plan\n') == (
    [('old {"a"}\nl2', "new"), ("cut", "")], ["The plan"])
with tempfile.TemporaryDirectory() as tmp:
    W = Path(tmp) / "w"
    run = [sys.executable, str(SCRIPTS / "research.py"), "draft", str(W), "--more"]
    assert "Part saved" in subprocess.run(run, input="first\n", capture_output=True, text=True).stdout
    assert R._whole_input(W, "draft", "last\n", False) == "first\nlast\n"
    assert R._whole_input(W, "draft", "fresh\n", False) == "fresh\n"
print("ALL OK")
