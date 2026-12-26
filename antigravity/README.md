# Research Agent for Antigravity (2.1)

The easiest install is the one-line installer in the [main README](../README.md), which also explains how it works and what leaves your computer. To install manually:

```bash
git clone https://github.com/Wavexyz/research-agent && cd research-agent
agy plugin install ./antigravity
mkdir -p ~/.gemini/config/agents && cp antigravity/agents/research-agent.md ~/.gemini/config/agents/   # optional: lists it under Custom Agents
```

Use it:

- Restart Antigravity, then pick **research-agent** in the agent selector, or type `/research-agent <question>`. Allow the research command when asked.

What's inside:

- `skills/research-agent`: the steps, reference guides and scripts.
- `agents/research-agent.md`: the main agent you pick in the agent selector.

The files in `skills/research-agent` are built from `shared/`; edit them there and run `python3 scripts/build.py`.
