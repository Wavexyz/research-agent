#!/usr/bin/env python3
"""Build every package from shared/. Run after editing anything in shared/ (python3 scripts/build.py).

shared/scripts            -> all four packages
shared/SKILL.template.md  -> Claude Code, Codex, Antigravity (Hermes has its own SKILL.md and references)
shared/references         -> Claude Code, Codex, Antigravity
"""
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SHARED = ROOT / "shared"
PASTE = ("When `fix` (or a clean `draft`) prints `READY`, it shows the final report. Send that report to the user as it is, with "
         "its links and the `Checked copy:` line, and nothing else.")
HOSTS = {
    "claude-code": {
        "dir": "claude-code/skills/research-agent", "SKILL": "${CLAUDE_SKILL_DIR}", "ME": "anthropic",
        "FRONT": 'allowed-tools:\n  - Bash(python3 "${CLAUDE_SKILL_DIR}/scripts/research.py" *)\n',
        "HOSTNOTE": "Set the Bash timeout to 600000 for `gather`, `draft` and `fix`, and run them in the foreground. "
                    "A command over 9,000 characters is refused: send a long report or list of edits in parts, with `--more` on every "
                    "part but the last (`RA draft W --more <<'REPORT'`, then `RA draft W --size deep <<'REPORT'` with the rest). "
                    "Split between paragraphs, or between edits. If a long output was saved to a file, open it with Read, not grep.",
        "DELIVER": "When `fix` (or a clean `draft`) prints `READY`, your whole reply is the one line it gives you, starting with "
                   "`Full checked report:`. On the user's screen that line is replaced by the report itself, links included. "
                   "Do not retype or summarise the report: retyped wording was never checked.",
    },
    "codex": {
        "dir": "codex/skills/research-agent", "SKILL": "<skill>", "ME": "openai", "FRONT": "", "DELIVER": PASTE,
        "HOSTNOTE": "`<skill>` is the full path of the folder this SKILL.md is in. These commands need internet access, and the check "
                    "starts another AI tool, so the sandbox blocks them: ask to run each one outside the sandbox from the first "
                    "call, with the reason \"search the web and check the report\".",
    },
    "antigravity": {
        "dir": "antigravity/skills/research-agent", "SKILL": "<skill>",
        "ME": "<maker of the model you run on: google or anthropic>", "FRONT": "", "DELIVER": PASTE,
        "HOSTNOTE": "`<skill>` is the full path of the folder this SKILL.md is in. Run each command in the foreground and wait for it to finish.",
    },
}

for host, h in HOSTS.items():
    d = ROOT / h["dir"]
    shutil.rmtree(d, ignore_errors=True)
    shutil.copytree(SHARED / "references", d / "references")
    shutil.copytree(SHARED / "scripts", d / "scripts", ignore=shutil.ignore_patterns("__pycache__"))
    (d / "scripts/host.txt").write_text(host + "\n")
    text = (SHARED / "SKILL.template.md").read_text(encoding="utf-8")
    for key in ("SKILL", "ME", "FRONT", "HOSTNOTE", "DELIVER"):
        text = text.replace("{{" + key + "}}", h[key])
    assert "{{" not in text
    (d / "SKILL.md").write_text(text, encoding="utf-8")
    print("built", h["dir"])
for f in (SHARED / "scripts").glob("*.py"):
    shutil.copy(f, ROOT / "hermes/skills/research/research-agent/scripts" / f.name)
print("copied scripts to hermes")
