# Research Agent for Claude Code

A Claude Code plugin: one skill and three agents. The easiest install is the one-line installer
in the [main README](../README.md). To install manually:

```bash
claude plugin marketplace add Wavexyz/research-agent
claude plugin install research-agent@research-agent
claude mcp add --scope user --transport http parallel https://mcp.parallel.ai/mcp
claude mcp add --scope user --transport http treg https://treg.to/mcp/   # then /mcp → treg → Authenticate
claude mcp add --scope user --transport http deepwiki https://mcp.deepwiki.com/mcp   # optional: GitHub repo research
```

If you already use the Parallel Search connector on claude.ai, Claude Code picks it up and you can
skip the Parallel line.

Use it:

- `claude --agent research-agent:research-agent`, then ask a research question, or
- in any session: `/research-agent:research-agent <question>`.

What's inside:

- `skills/research-agent`: the pipeline (plan → run → verify → cut → redraft gaps → compile → judge).
- `agents/research-agent.md`: the orchestrator, for use as the main agent.
- `agents/research-verifier.md`: verification subagent, one per track, run in parallel.
- `agents/research-judge.md`: Opus judge subagent (rubric scorecard, PASS at ≥ 8.0).

Outputs land in `research/<slug>/` in the working directory (`plan.md`, `ledger.md`, `cut.md`,
`report.md`, `judge/`).
