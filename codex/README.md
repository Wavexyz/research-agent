# Research Agent for Codex

A Codex skill plus two custom agents. The easiest install is the one-line installer in the
[main README](../README.md). To install manually:

```bash
git clone https://github.com/Wavexyz/research-agent && cd research-agent
cp -R codex/skills/research-agent ~/.codex/skills/
cp codex/agents/*.toml ~/.codex/agents/
codex mcp add parallel --url https://mcp.parallel.ai/mcp
codex mcp add treg --url https://treg.to/mcp/   # opens the Treg sign-in in your browser
codex mcp add deepwiki --url https://mcp.deepwiki.com/mcp   # optional: GitHub repo research
```

Use it: in `codex`, type `$research-agent <question>`, or ask for deep research.

- `skills/research-agent/`: the pipeline (plan → run → verify → cut → redraft gaps → compile → judge).
- `agents/research_verifier.toml`: verification subagent, one per track, run in parallel.
- `agents/research_judge.toml`: judge subagent (fresh context, high reasoning effort), PASS at ≥ 8.0.
