# Tool routing — minimum tool per question

Pick the cheapest tool that can answer each track. Parallel first; Treg only when Parallel
cannot produce the data or a structured source is clearly better.

## Decision list

- **Broad web investigation, docs, comparisons, fact discovery** → Parallel `web_search`
  (pass 2–5 related `search_queries` in one call; one call per independent objective).
- **Exact wording, numbers, PDFs, full pages** → Parallel `web_fetch` (several related URLs
  per call with a shared `objective`; `full_content: true` only when excerpts are insufficient).
- **Specialised datasets** → Parallel `find_verticals` then `search_vertical` when a vertical exists.
- **GitHub repositories** (how a library works, its architecture, APIs, config options, what a repo
  supports) → DeepWiki (optional): `read_wiki_structure` → `read_wiki_contents` or `ask_wiki_question`
  with `repoName` = `owner/repo`. Release dates, versions, issues and stars still come from the
  primary source (GitHub release/issue pages, package registry) via Parallel `web_fetch`.
- **Structured live data** (SEO/SERP, keyword volume, backlinks, people/company enrichment,
  job listings, reviews, maps/local, ads libraries, e-commerce) → Treg.
- **People at companies / LinkedIn / company search** → Treg (`people.search`,
  `linkedin.company.people`, `exa.people.search`, `exa.companies.search`).
- **Scrape a site Parallel could not read, crawl or map a site** → Treg Firecrawl /
  Crawl4AI endpoints (`firecrawl.web.scrape`, `firecrawl.web.map`, `crawl4ai.web.scrape`).
- **Last-30-days practitioner signal** → see below.

## Last 30 days (live consensus)

Use when the topic moves fast (tools, models, pricing, regulations, breaking changes).

1. Compute the window: today minus 30 days → today.
2. Use at least two channels:
   - Parallel `web_search` with the window in the objective ("published after YYYY-MM-DD")
     and queries such as `site:reddit.com`, `site:news.ycombinator.com`, `site:x.com` plus
     the current month/year.
   - Treg X / Reddit search endpoints (`catalog_search("x recent posts search")`,
     `catalog_search("reddit search posts")`).
3. Separate firsthand reports (benchmarks, configs, code, measured results) from hype.
   Hype goes to `cut.md`.

## DeepWiki (optional, GitHub repos)

- Use only when a track is about a specific public GitHub repo and DeepWiki is connected.
- Start with `read_wiki_structure` to see the topics, then read only the relevant pages or ask one
  focused question. Free, no sign-in.
- DeepWiki pages are AI-generated summaries of the code. Treat them as leads: a claim is verified only
  when the repo itself (README, docs, source file, release notes) confirms it. Cite the repo URL,
  not the DeepWiki page.

## Treg procedure (every time)

1. `catalog_search` with task words + the output fields you need.
2. `catalog_get` on the candidate when price varies or there is no `call_template`.
   Rank by: matches the inputs you hold > high success rate with real sample size >
   lowest price > recent last-OK.
3. `balance` before any loop or multi-call batch.
4. `call` with `max_cost_usd` when price varies. Use `:free` endpoint ids while daily free
   calls remain.
5. On 429 / 5xx / timeout switch to the next reliable provider and note it. On 4xx fix params.
6. Record `call_id` and `cost_usd` in `raw/pass-<N>.md`.
7. Read-only only: refuse endpoints that post, send, publish, update, or delete.

## Budget defaults

- Pass 1: ≤ 12 calls total. Gap passes: ≤ 6 calls each.
- Treg: ≤ $0.50 per research task without asking.
