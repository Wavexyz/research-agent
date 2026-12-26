# Research Agent for Claude Code (2.1)

The easiest install is the one-line installer in the [main README](../README.md), which also explains how it works and what leaves your computer. To install manually:

```bash
claude plugin marketplace add Wavexyz/research-agent
claude plugin install research-agent@research-agent
```

Use it:

- `claude --agent research-agent:research-agent`, then ask a research question, or
- in any session: `/research-agent:research-agent <question>`.

What's inside:

- `skills/research-agent`: the steps, reference guides and scripts.
- `agents/research-agent.md`: the persona, for use as the main agent.
- `hooks/`: shows the checked report in place of the link to it. It changes the screen only; the transcript keeps the link.

The files in `skills/research-agent` are built from `shared/`; edit them there and run `python3 scripts/build.py`.
