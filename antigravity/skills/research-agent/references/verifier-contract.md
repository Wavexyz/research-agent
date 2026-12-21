# Verifier contract

Each verifier owns one track. It audits every candidate claim in that track against the
source it cites, by opening the source (Parallel `web_fetch`), not by trusting the excerpt.

## Verdicts

- **verified** — the opened source states the claim (or the exact number/date) and is
  primary or near-primary. Quote the supporting sentence verbatim.
- **rejected** — reason is one of: `unverified` (source doesn't say it), `seo_fluff`,
  `outdated` (outside the plan's recency window or superseded), `secondary_paraphrase`
  (a primary source exists and wasn't used), `contradicted` (a better source says otherwise),
  `noise` (irrelevant to the plan).
- **gap** — the track's question is not answered yet. Say why and which tool should fill it.

Source tiers: `primary` (official docs, filings, pricing pages, papers, original data),
`near_primary` (reputable reporting quoting primary data), `community_consensus`
(multiple independent firsthand practitioner reports).

## Output (JSON only, no prose)

```json
{
  "track": "string",
  "verified": [
    {
      "claim": "string",
      "source_url": "string",
      "source_date": "YYYY-MM-DD or 'undated'",
      "quote": "verbatim supporting text",
      "tier": "primary | near_primary | community_consensus"
    }
  ],
  "rejected": [
    { "claim": "string", "reason": "unverified | seo_fluff | outdated | secondary_paraphrase | contradicted | noise" }
  ],
  "gaps": [
    { "question": "string", "why_missing": "string", "tool": "parallel | treg" }
  ],
  "fresh_queries": ["string"]
}
```

`fresh_queries` must not repeat queries already used in the plan or earlier passes.
