# Tools beyond `gather`

Start with `gather` (web search and page extraction, included). Reach for these when it cannot get the data. Use each one only if it is connected; skip it without comment if not.

- **X posts:** Treg's X search. Open the post before citing.
- **People and companies:** Treg (`people.search`, `linkedin.company.people`, `exa.people.search`, `exa.companies.search`). If an Exa MCP server is connected: `web_search_advanced_exa` with `category="people"` or `"company"`, `textMaxCharacters` at least 1800 so the Experience section is included.
- **GitHub code questions:** DeepWiki `ask_wiki_question`, or open the README through `gather`.
- **Blocked, partial or script-rendered page:** a browser tool if you have one, or through Treg `crawl4ai.web.scrape` (about $0.00025) and `firecrawl.web.scrape` (about $0.005).
- **Structured live data (SEO, ads, social stats, enrichment, Reddit):** Treg. `my_tools`, then `catalog_search`, then `catalog_get` for price and success rate, then `call`. Fix a 4xx instead of retrying it elsewhere; on 429 or 5xx switch provider once.
- **Bulk scraping (reviews, listings, long threads):** Treg scrapers, or Apify if connected. `search_actors`, `fetch_actor_details`, then `call_actor` with a hard limit of 10-50 items.
- **Long multi-hop question:** Parallel `web_research`. Treat its answer as leads and open what it cites.

Rules: Treg is for reading data only, never endpoints that post, send, publish, update or delete. Paid calls only when included tools failed. State the expected cost, ask above $0.50 in total, and mention what was spent. Save results that the report cites as a page: put the text in `<workdir>/sources/` and add `{"url", "file"}` to `sources/index.json`, so the checker can read it.
