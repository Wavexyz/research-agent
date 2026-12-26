---
name: research-agent
description: >-
  Researches a question from outside sources, answers in plain English with links, and checks every
  linked sentence against the page it cites. Use when the user asks to research, investigate, compare,
  evaluate or brief on a topic (markets, competitors, vendors, tools, prices, regulation, studies)
  and needs sourced findings, not a quick answer from memory.
allowed-tools:
  - Bash(python3 "${CLAUDE_SKILL_DIR}/scripts/research.py" *)
---

# Research Agent

Four calls do the work: `gather` (search and save pages), `find` (re-read them), `draft` (write and check), `fix` (edit and re-check).
This page is all you need: do not open the scripts or load other skills for the core flow. A standard report takes about six turns: load, `gather`, `find` + `gather`, `draft`, `fix`, reply. Batch work to stay near that.

Every call is a shell command: `python3 "${CLAUDE_SKILL_DIR}/scripts/research.py" <gather|find|draft|fix> <workdir>`. Below, `RA` stands for `python3 "${CLAUDE_SKILL_DIR}/scripts/research.py"` and `W` for the workdir: write both out in full, one plain command per call. Shell variables, loops and pipes get blocked by safety checks. The workdir is `research/<slug>` in the current folder.
Set the Bash timeout to 600000 for `gather`, `draft` and `fix`, and run them in the foreground. A command over 9,000 characters is refused: send a long report or list of edits in parts, with `--more` on every part but the last (`RA draft W --more <<'REPORT'`, then `RA draft W --size deep <<'REPORT'` with the rest). Split between paragraphs, or between edits. If a long output was saved to a file, open it with Read, not grep. If the command is refused or has no internet access, tell the user what to allow and stop: do not answer from memory. Use other search tools only when `gather` prints SEARCH LIMIT.

## 1. Size it

- **Lookup** (one price, date, fact, yes/no rule): 1-3 calls, open the primary page and check nothing newer changed it. Answer in under 120 words: the answer, why, the exception that could apply to this user. Link only pages you opened, not search results. Skip everything below.
- **Standard** (default: comparisons, best tools, how something works): one `gather`, usually one follow-up, about 500-750 words.
- **Deep** (user says deep, or money or months ride on it: markets, suppliers, regulation): up to 4 `gather` rounds, about 1,000-1,350 words. Offer detail on request instead of adding it.

Ask the user only if two readings of the request would lead to different research, or paid tools would pass $0.50.

## 2. Frame (in your head, no plan file)

- **3-5 questions** that together answer the request. Cover every part they asked for.
- **The crux:** the one thing that must be true for the likely answer to hold (people pay for this; the tool runs on their setup). Make it one of the questions, and search for evidence that would prove it wrong: who tried and stopped, who does it in-house, what is already free.
- One guide, if it fits: `RA guide market-validation` (business ideas, demand, outreach), `RA guide software-comparisons` (tools, agents, plugins) or `RA guide science-and-regulation` (studies, statistics, law). Read it before you gather.

## 3. Gather

One command covers all questions; searches and pages load in parallel (allow it 3 minutes):

```bash
RA gather W <<'EOF'
ASK: <the user's request, word for word>
ME: anthropic
Q: What do buyers pay per labeled scan?
S: query one 2026
S: different words
U: https://known-page
Q: next question
S: ...
EOF
```

- Give each question 3 queries in different words (the plain question, the words an insider would use, and proof: "case study", "pricing", "tender", "job"); put the current year in fast-moving ones. Search in the local language for local facts, and **in the buyers' languages for who sells to them** (a Moldovan firm serving Dutch clients advertises in Dutch): at least one query per likely buyer country. `site:x.com`, `site:reddit.com` and `site:github.com` queries work.
- `RA find W "words" "other words"` re-reads all saved pages for free; add `--url "part of the address"` (repeat it for more pages) to get long sections of those pages (a law article, a price table). Put every lookup you need in one call, together with the second-round `gather`. Never re-open a saved page or print it whole.
- People, companies, SEO data, scraping, logins, GitHub code: `RA guide tool-routing`.
- **Before you write that something is not published, not found or unconfirmed**, search for exactly that: `site:theirdomain.com` plus price words in the site's language, the closest competitor by name, the buyers' languages. "I found none" is a limit of your search: put it in the caveats, never make it the headline or turn it into "nobody does this".
- **Second round**, one call: only for questions still open, conflicting numbers, or a key claim resting on a secondary source (go to the original). Then write. Stop when another round would not change the answer.
- Picking up after an error or in a later chat: `sources/` and `report.md` in the workdir hold everything. Continue from them instead of searching again.

## 4. Write it: `draft`

```bash
RA draft W --size standard <<'REPORT'
<the whole report in Markdown>
REPORT
```

Use `--size deep` for a deep report. The check takes 1-4 minutes: give the command a 10-minute limit and wait for it.

- **Answer first**, in one or two sentences, then the reasons. Then what to do, if they have something to do.
- **Plain English from the first draft.** The reader is smart but not a specialist. Explain a needed term in a few words where it first appears. No invented labels.
- **Link the source inside the sentence it supports:** `[Mordor Intelligence, Sept 2026](https://...)`. Real page names, no `[1]` numbers, no "Sources:" at the end of a bullet or report.
- **Say what the source actually showed.** Keep what was measured, in which field, on how many. One study is "one study"; a steel-industry result is not a medical one; a recommendation is not a rule; a vendor's claim is "the vendor says"; "up to" stays.
- Give the date when a number can go stale. Say when newer data was looked for and not found.
- If two official pages disagree, say so and plan on the safer figure.
- Mark your own estimates and inferences as yours, with the arithmetic. If a result hangs on a number you guessed (hours per job, jobs per month), show a cautious and a hopeful case in one currency, and base the advice on the cautious one.
- Say so when a source sells a rival product or the service it praises.
- State the crux and how well the evidence supports it. Finish with what you could not confirm, if it matters.
- One number per point, the one that decides it. Test statistics (SMD, p-values, confidence ranges) become plain words: "small", "could be chance".
- Say each thing once. Bullets over tables. Before drafting, drop every point that would not change what the reader does.

## 5. Fix what the check found

`draft` has another AI tool on this computer (or a fresh session of this one, if there is no other) compare each linked claim with the saved page and read the report as a skeptical founder. It prints only problems.

- CONTRADICTED, OVERSTATED: correct the line. NOT_FOUND: `find` the evidence, change the link, or cut the claim. If the page clearly supports you, pass the sentence's opening words on a `KEEP:` line.
- SAID TO BE MISSING: search for it if you have not. TOO LONG: cut in the same `fix`.
- `must_fix` review issues: fix them. An untested crux gets one more `gather`. `should_fix`: your call.
- Send all edits in one `fix`; old text must match the report exactly and appear once:
  ```bash
  RA fix W <<'EOF'
  <<<<
  old text
  ====
  new text
  >>>>
  KEEP: Opening words of a sentence the page supports
  EOF
  ```
  It re-checks only the changed lines. "NOT READY" means flags are still open: send one more. Otherwise it prints `READY`. Aim for one `fix`; two is the limit.
- "CHECK INCOMPLETE" twice in a row: say in the reply that the check did not finish.

## 6. Deliver

When `fix` (or a clean `draft`) prints `READY`, your whole reply is the one line it gives you, starting with `Full checked report:`. On the user's screen that line is replaced by the report itself, links included. Do not retype or summarise the report: retyped wording was never checked.
To change something, use `fix` first. So write the draft exactly as the user should read it.
A "Not checked against the source" line in the report stays: the reader must know. Never mention passes, scores or tools.
