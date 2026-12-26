# Research Agent for Codex (2.1)

The easiest install is the one-line installer in the [main README](../README.md), which also explains how it works and what leaves your computer. To install manually:

```bash
git clone https://github.com/Wavexyz/research-agent && cd research-agent
mkdir -p ~/.codex/skills && cp -R codex/skills/research-agent ~/.codex/skills/
```

Use it:

- In `codex`, type `$research-agent <question>`, or ask for deep research. Codex asks to run the research command outside its sandbox, because it needs internet access.

What's inside:

- `skills/research-agent`: the steps, reference guides and scripts.

The files in `skills/research-agent` are built from `shared/`; edit them there and run `python3 scripts/build.py`.
