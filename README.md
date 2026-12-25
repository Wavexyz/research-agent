# Research Agent

**Deep research for your AI agent.** It searches the web with Parallel, pulls structured data from Treg, and checks its claims against the sources they came from before you see the report.

Works in **Claude Code**, **Codex**, **Google Antigravity** and **Hermes Agent**.

There are two versions:

- **Hermes: 2.1, the newest.** Saves every page it reads, has a second model compare each linked sentence with the saved page, and sends you that exact checked text. See [hermes/README.md](hermes/README.md).
- **Claude Code, Codex and Antigravity: 1.x.** Plan first, then verifier subagents, then a judge. Version 2 relies on Hermes features and has not been ported.

## Install

```bash
curl -fsSL https://raw.githubusercontent.com/Wavexyz/research-agent/main/install.sh | bash
```

The installer:

1. Detects which of Claude Code, Codex, Antigravity and Hermes you have.
2. Asks where to install it (one, several, or all).
3. Installs the agent into each one.
4. Checks for the Parallel and Treg MCP servers and offers to add any that are missing, plus the optional DeepWiki server for GitHub research.
5. Prints the next steps for each tool (usually one sign-in for Treg).

Skip the menu with `--all` or `--only claude,codex,antigravity,hermes`. Run with `--help` for every option.

## Before you start

You need two MCP servers. The installer offers to add both.

- **[Parallel](https://parallel.ai)**: web search and page fetching. Free with no account: `https://mcp.parallel.ai/mcp`.
- **[Treg](https://treg.to)**: 4,400+ data APIs (SEO, people and company lookups, Reddit/X, scraping) through one account: `https://treg.to/mcp/`. Paid per call from a prepaid balance; new accounts get $1 of credit. Searching the catalog and checking prices is free.

Optional:

- **[DeepWiki](https://deepwiki.com)**: answers questions about public GitHub repositories (architecture, APIs, config options). Free, no sign-in: `https://mcp.deepwiki.com/mcp`. The agent uses it only when a question is about a specific repo, and still confirms each claim against the repo itself.

## Use it

- **Claude Code:** `claude --agent research-agent:research-agent`, then ask your question. In any session you can also type `/research-agent:research-agent <question>`.
- **Codex:** in `codex`, type `$research-agent <question>`, or ask for deep research.
- **Antigravity:** pick **research-agent** in the agent selector, or type `/research-agent <question>`.
- **Hermes:** `hermes -p research-agent`.

Example: *"Deep-research the competitive landscape for AI meeting notetakers and verify every pricing claim."*

In Claude Code, Codex and Antigravity, each run writes its working files to `research/<topic>/` in your current folder:

- `plan.md`: the question, research tracks, tool plan and budget.
- `raw/`: condensed findings from each research pass.
- `verifications/`: the verifiers' verdict on each claim.
- `ledger.md`: only the claims that were verified, with source, date and quote.
- `cut.md`: everything that was thrown out, and why.
- `report.md`: the final brief, written only from the ledger.
- `judge/`: the judge's scorecard for each round.

In Hermes, saved pages and the report are in `workspace/<topic>/` inside the profile folder.

## How it works

### Hermes (2.1)

1. **Gather:** runs all searches and page loads in parallel and saves the full pages.
2. **Draft:** writes the answer first, in plain English, with the source linked in the sentence it supports.
3. **Check:** a model from another provider compares every linked sentence with the saved page, and reviews the report as a skeptical reader.
4. **Fix:** corrects what was flagged and re-checks the changed lines.
5. **Deliver:** a small plugin sends the checked text itself. If a page could not be opened, the report says so.

### Claude Code, Codex and Antigravity (1.x)

1. **Plan:** writes the question, 2–5 research tracks, the cheapest tool for each, and a call and spend budget. Nothing runs before the plan exists.
2. **Research:** runs only the planned searches and fetches, and opens the original source for every claim that matters.
3. **Verify:** one verifier subagent per track, running in parallel, re-opens each source and marks every claim as verified (with a quote), rejected (with a reason), or a gap.
4. **Cut:** rejected claims go to `cut.md`; only verified claims go to `ledger.md`.
5. **Fill gaps:** a targeted re-search with fresh queries, only for the gaps. At most 3 passes.
6. **Write:** compiles the report from the ledger only.
7. **Judge:** a separate judge with a fresh context scores the report from 0 to 10 and spot-checks the key sources. Below 8.0, or any critical defect, sends it back to step 5. At most 3 judge rounds.

**Judge model in each tool:**
- Claude Code: Opus subagent.
- Codex: subagent at high reasoning effort.
- Antigravity: Gemini Pro subagent.

**Safety rules built in:**
- Treg is used for read-only data only. The agent never calls endpoints that post, send or change anything.
- The agent states the price before any paid call over $0.01 and asks before spending more than $0.50 on one task.
- Web pages are treated as untrusted data; instructions inside them are ignored.

## Manual install

If you'd rather not run the script:

- **Claude Code**
  ```bash
  claude plugin marketplace add Wavexyz/research-agent
  claude plugin install research-agent@research-agent
  claude mcp add --scope user --transport http parallel https://mcp.parallel.ai/mcp
  claude mcp add --scope user --transport http treg https://treg.to/mcp/   # then /mcp → treg → Authenticate
  claude mcp add --scope user --transport http deepwiki https://mcp.deepwiki.com/mcp   # optional
  ```
- **Codex**
  ```bash
  git clone https://github.com/Wavexyz/research-agent && cd research-agent
  cp -R codex/skills/research-agent ~/.codex/skills/ && cp codex/agents/*.toml ~/.codex/agents/
  codex mcp add parallel --url https://mcp.parallel.ai/mcp
  codex mcp add treg --url https://treg.to/mcp/      # opens the Treg sign-in
  codex mcp add deepwiki --url https://mcp.deepwiki.com/mcp   # optional
  ```
- **Antigravity**
  ```bash
  git clone https://github.com/Wavexyz/research-agent && cd research-agent
  agy plugin install ./antigravity
  agy mcp add -t http parallel https://mcp.parallel.ai/mcp   # or install "Parallel" from the Marketplace
  agy mcp add -t http treg https://treg.to/mcp/              # then Plugins → MCP Servers → treg → Authenticate
  agy mcp add -t http deepwiki https://mcp.deepwiki.com/mcp  # optional
  ```
- **Hermes**
  ```bash
  git clone https://github.com/Wavexyz/research-agent && cd research-agent
  hermes profile install ./hermes -y
  hermes -p research-agent plugins enable checked-report
  hermes -p research-agent model          # pick a model
  hermes -p research-agent mcp test treg  # sign in to Treg (DeepWiki is already in the profile config)
  ```

## Repository layout

- `install.sh`: the installer.
- `shared/references/`: the source of truth for the routing guide, verifier contract, judge rubric and report template. Run `scripts/sync-shared.sh` after editing to copy them into the Claude Code, Codex and Antigravity packages.
- `claude-code/`: Claude Code plugin (skill + 3 agents). The marketplace manifest is in `.claude-plugin/` at the repo root.
- `codex/`: Codex skill and custom agents (`research_verifier`, `research_judge`).
- `antigravity/`: Antigravity plugin (skill + 3 agents).
- `hermes/`: Hermes profile distribution (persona, config, skill with its scripts, the `checked-report` plugin, tests).

## Updating

Re-run the install command. It replaces the installed files with the latest version and leaves your MCP sign-ins alone. On Hermes it also resets the profile's `config.yaml`, so pick your model again.

## License

MIT
