# Research Agent

**Deep research for your AI agent.** It searches the web with Parallel, pulls structured data from Treg, and checks its claims against the sources they came from before you see the report.

Works in **Claude Code**, **Codex**, **Google Antigravity** and **Hermes Agent**.

All four use the same research and checking code. They differ in how the finished report reaches you (see [How it works](#how-it-works)).

## Install

```bash
curl -fsSL https://raw.githubusercontent.com/Wavexyz/research-agent/main/install.sh | bash
```

The installer:

1. Detects which of Claude Code, Codex, Antigravity and Hermes you have.
2. Asks where to install it (one, several, or all).
3. Installs the agent into each one.
4. Offers to add two optional MCP servers, Treg and DeepWiki.
5. Prints the next steps for each tool.

Skip the menu with `--all` or `--only claude,codex,antigravity,hermes`. Run with `--help` for every option.

## Before you start

- **Python 3.9 or newer.** Nothing to `pip install`.
- **Web search works out of the box** through [Parallel](https://parallel.ai), free and with no account. The free tier has an hourly limit; a few long reports in an hour can reach it. Then the agent uses its tool's own web search and loads pages directly. To lift the limit, save a Parallel API key (calls are then billed to your Parallel account):
  ```bash
  mkdir -p ~/.config/research-agent && echo "YOUR_KEY" > ~/.config/research-agent/parallel_api_key && chmod 600 ~/.config/research-agent/parallel_api_key
  ```
  In Hermes, set `PARALLEL_API_KEY` in the profile's `.env` instead.
- **A second AI tool makes the check stronger.** If you have more than one of Claude Code, Codex and Antigravity installed and signed in, one checks the other's work. With only one, a fresh session of the same tool does it, which is weaker. Set `RESEARCH_AGENT_CHECKER=claude` (or `codex`, `agy`) to choose. In Hermes, the check uses another signed-in provider.

**What leaves your computer:** search queries go to Parallel. The report and excerpts of the pages it cites go to the AI tool that does the check, and use that plan's allowance. If your questions are confidential, keep that in mind.

Optional extras:

- **[Treg](https://treg.to)**: 4,400+ data APIs (SEO, people and company lookups, Reddit/X, scraping) through one account. Paid per call from a prepaid balance.
- **[DeepWiki](https://deepwiki.com)**: answers questions about public GitHub repositories. Free, no sign-in.

## Use it

- **Claude Code:** `claude --agent research-agent:research-agent`, then ask your question. In any session you can also type `/research-agent:research-agent <question>`.
- **Codex:** in `codex`, type `$research-agent <question>`, or ask for deep research.
- **Antigravity:** pick **research-agent** in the agent selector, or type `/research-agent <question>`.
- **Hermes:** `hermes -p research-agent`.

Example: *"Deep-research the competitive landscape for AI meeting notetakers and verify every pricing claim."*

The first time, your tool may ask permission to run the research command:

- **Codex:** the command needs internet access, so Codex asks to run it outside its sandbox. Its automatic reviewer sometimes refuses to send a business question to an outside search service; approve it yourself if you are fine with that.
- **Antigravity:** allow `python3 .../research-agent/scripts/research.py` when asked. In our tests with Gemini, full reports took 7 to 16 minutes there, against 2 to 6 minutes in the other tools.

Files are saved in `research/<topic>/` in your current folder (Hermes: `workspace/<topic>/` in the profile folder): `sources/` has every page it read, `reply.md` is the final checked report.

## How it works

1. **Gather:** runs all searches and page loads in parallel and saves the full pages.
2. **Draft:** writes the answer first, in plain English, with the source linked in the sentence it supports.
3. **Check:** a second model compares every linked sentence with the saved page, and reviews the report as a skeptical reader.
4. **Fix:** corrects what was flagged and re-checks the changed lines.
5. **Deliver:** you get the checked text. If a cited page could not be opened, the report says so.

The check confirms that a page says what the report claims. It cannot tell you that the page itself is right, so open the source before acting on anything important.

**How the report reaches you:**

- **Hermes and Claude Code:** a small hook puts the checked file itself on screen, so no wording can change after the check.
- **Codex and Antigravity:** neither lets a plugin replace a reply, so the model copies the checked text out. The reply ends with the path of the checked file, in case you want to compare.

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
  ```
- **Codex**
  ```bash
  git clone https://github.com/Wavexyz/research-agent && cd research-agent
  mkdir -p ~/.codex/skills && cp -R codex/skills/research-agent ~/.codex/skills/
  ```
- **Antigravity**
  ```bash
  git clone https://github.com/Wavexyz/research-agent && cd research-agent
  agy plugin install ./antigravity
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
- `shared/`: the source of truth: scripts, reference guides and the skill template. After editing, run `python3 scripts/build.py` to rebuild every package.
- `claude-code/`: Claude Code plugin (skill, main agent, display hook). The marketplace manifest is in `.claude-plugin/` at the repo root.
- `codex/`: Codex skill.
- `antigravity/`: Antigravity plugin (skill, main agent).
- `hermes/`: Hermes profile distribution (persona, config, skill with its scripts, the `checked-report` plugin) and the offline tests.

## Updating

Re-run the install command. It replaces the installed files with the latest version and leaves your MCP sign-ins alone. On Hermes it also resets the profile's `config.yaml`, so pick your model again.

Coming from 1.x: the plan, verifier and judge stages are gone, and so are the `plan.md`, `ledger.md` and `judge/` files. Old `research/` folders are left as they are.

## License

MIT
