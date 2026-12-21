# Research Agent (Claude Code plugin)

Plan-first deep research with claim-by-claim verification and an Opus judge gate.

## Requires

- **Parallel** MCP (web search + fetch):
  `claude mcp add --scope user --transport http parallel https://mcp.parallel.ai/mcp`
  (or the Parallel Search connector on claude.ai, which Claude Code picks up).
- **Treg** MCP (structured/live data, people/company lookups, Firecrawl, X/Reddit):
  `claude mcp add --scope user --transport http treg https://treg.to/mcp/`, then `/mcp` → treg → Authenticate.

## What's inside

- `skills/research-agent` — the pipeline: plan → run → verify → cut → redraft gaps → compile → judge.
- `agents/research-agent.md` — orchestrator, usable as the main agent.
- `agents/research-verifier.md` — verification subagent (one per track, run in parallel).
- `agents/research-judge.md` — Opus judge subagent (rubric scorecard, PASS ≥ 8.0).

## Install

```bash
claude plugin marketplace add <path-or-github-repo>
claude plugin install research-agent@research-agent
```

## Use

- `claude --agent research-agent:research-agent`, then ask a research question, or
- in any session: `/research-agent:research-agent <question>`.

Outputs land in `research/<slug>/` in the working directory (`plan.md`, `ledger.md`, `cut.md`,
`report.md`, `judge/`).
