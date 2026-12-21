# Research Agent (Antigravity plugin)

Plan-first deep research with claim-by-claim verification and a Gemini Pro judge gate.

## Requires

- **Parallel** MCP (web search + fetch) — e.g. the Parallel plugin from the Antigravity Marketplace.
- **Treg** MCP (`https://treg.to/mcp/`) — structured/live data, people/company lookups, Firecrawl, X/Reddit.

## What's inside

- `skills/research-agent` — the pipeline: plan → run → verify → cut → redraft gaps → compile → judge.
- `agents/research-agent.md` — selectable main agent.
- `agents/research-verifier.md` — verification subagent (one per track, run concurrently).
- `agents/research-judge.md` — Gemini Pro judge subagent (rubric scorecard, PASS ≥ 8.0).

## Use

- Pick **research-agent** in the agent selector, or type `/research-agent <question>`.
- Outputs land in `research/<slug>/` in the current workspace (`plan.md`, `ledger.md`, `cut.md`,
  `report.md`, `judge/`).

## Install

```bash
agy plugin validate --strict .
agy plugin install .
```
