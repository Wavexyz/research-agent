# Research Agent for Hermes

A Hermes profile distribution. The easiest install is the one-line installer in the
[main README](../README.md). To install manually:

```bash
git clone https://github.com/Wavexyz/research-agent && cd research-agent
hermes profile install ./hermes -y
hermes -p research-agent model          # pick the model this profile uses
hermes -p research-agent mcp test treg  # one-time Treg sign-in
hermes -p research-agent
```

- **Web research:** Hermes' built-in `web_search` / `web_extract` pinned to Parallel (set
  `PARALLEL_API_KEY` in the profile `.env`), plus the keyless Parallel MCP server.
- **Data:** the Treg MCP server (OAuth).
- **GitHub repos (optional):** the DeepWiki MCP server, already in the profile config (free, no sign-in).
- **Verifiers:** `delegate_task` batches with a JSON output schema.
- **Judge:** `skills/research/research-agent/scripts/judge_report.py` calls a different
  provider than the profile's own model (Anthropic, xAI, Google, OpenAI Codex or OpenRouter,
  whichever is authenticated). If none is available, the skill falls back to a same-provider
  judge subagent and says so in its telemetry.
