# Research Agent for Hermes (2.1)

Researches a question, answers in plain English with links on the claims, and checks each linked
sentence against the page it cites before you see it. The easiest install is the one-line installer
in the [main README](../README.md). To install manually:

```bash
git clone https://github.com/Wavexyz/research-agent && cd research-agent
hermes profile install ./hermes -y
hermes -p research-agent plugins enable checked-report   # also reloads a running gateway
hermes -p research-agent model                           # pick the model this profile uses
hermes -p research-agent mcp test treg                   # one-time Treg sign-in
hermes -p research-agent
```

## How it works

1. **`gather`** runs all searches and page loads in parallel. Full pages are saved to
   `workspace/<topic>/sources/` in the profile folder; only matching passages reach the model.
2. **`find`** re-reads saved pages without another web call.
3. **`draft`** writes the report. A second model compares each linked sentence with the saved page,
   and a reviewer reads the whole report as a skeptical founder.
4. **`fix`** applies corrections and re-checks only the changed lines.
5. **The `checked-report` plugin** sends the checked file itself. Without it, models tend to retype
   the report after the check and add new errors. Keep it enabled: without it the reply is only a
   `[[send-report:...]]` line.

A single fact gets a short answer. Comparisons run to about 500-750 words, and deep research to about
1,000-1,350. If a cited page could not be opened, the report says how many sentences were not checked.

## Good to know

- **Second model:** the check works best with a second provider signed in (`hermes auth`): Anthropic,
  OpenAI Codex, xAI, Google or OpenRouter. With only one, your own model does the check, which is weaker.
- **Search:** Hermes' built-in web tools, set to Parallel. `PARALLEL_API_KEY` in the profile `.env` is
  optional; without it the free tier is used, with lower rate limits.
- **Data:** the Treg MCP server (sign-in needed) and DeepWiki for GitHub repos (free). Exa and Apify
  are used only if you connect them.
- **Tests:** `python3 hermes/tests/test_research.py` runs offline.

## Upgrading from 1.x

Version 2 replaces the plan, verifier and judge stages with the steps above. It no longer writes
`research/<topic>/` in your current folder. Updating keeps your `.env`, memory and sessions but
replaces `config.yaml`, so pick your model again afterwards.
