# Research Agent for Antigravity

An Antigravity plugin: one skill and three agents. The easiest install is the one-line installer
in the [main README](../README.md). To install manually:

```bash
git clone https://github.com/Wavexyz/research-agent && cd research-agent
agy plugin install ./antigravity
cp antigravity/agents/research-agent.md ~/.gemini/config/agents/   # optional: also list it under Custom Agents
```

It needs two MCP servers:

- **Parallel:** install "Parallel" from the Antigravity Marketplace, or run
  `agy mcp add -t http parallel https://mcp.parallel.ai/mcp`.
- **Treg:** `agy mcp add -t http treg https://treg.to/mcp/`, then Plugins → MCP Servers → treg → Authenticate.
- **DeepWiki** (optional, for GitHub repo research): `agy mcp add -t http deepwiki https://mcp.deepwiki.com/mcp`.

Use it: restart Antigravity, then pick **research-agent** in the agent selector, or type
`/research-agent <question>`. Outputs land in `research/<slug>/` in the current workspace.

What's inside:

- `skills/research-agent`: the pipeline (plan → run → verify → cut → redraft gaps → compile → judge).
- `agents/research-agent.md`: the main agent you pick in the agent selector.
- `agents/research-verifier.md`: verification subagent, one per track, run in parallel.
- `agents/research-judge.md`: Gemini Pro judge subagent (rubric scorecard, PASS at ≥ 8.0).
