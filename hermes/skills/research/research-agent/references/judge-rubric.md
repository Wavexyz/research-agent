# Judge rubric

The judge grades `report.md` adversarially against `plan.md` and `ledger.md`. It did not
write the report and must not give the benefit of the doubt.

## Dimensions (0.0–10.0 each)

1. **factual_verification (30%)** — every material number, date, ranking, price, and technical
   claim appears in the ledger with a URL. Any claim missing from the ledger, invented citation,
   or snippet-only guess caps this at ≤ 5.0.
2. **signal_to_noise (25%)** — no filler, marketing fluff, padded intros/outros, repetition,
   or vague hedging that hides missing facts.
3. **plan_coverage (20%)** — answers every track and decision criterion in the plan. A missing
   core track caps this at ≤ 6.0.
4. **freshness_recency (15%)** — for fast-moving topics, reflects current reality and states
   source dates.
5. **actionability_depth (10%)** — reads like a narrow expert: trade-offs, thresholds, caveats,
   what would change the conclusion.

## Score and verdict

`overall = 0.30*fv + 0.25*sn + 0.20*pc + 0.15*fr + 0.10*ad` (one decimal).

- **PASS:** overall ≥ 8.0 AND `critical_defects` is empty.
- **FAIL:** otherwise. Critical defects include: a core claim not in the ledger, a fabricated or
  wrong citation, a missed core track, a contradiction with the ledger, significant residual slop.

## Output (JSON only)

```json
{
  "overall_score": 0.0,
  "verdict": "PASS | FAIL",
  "dimension_scores": {
    "factual_verification": 0.0,
    "signal_to_noise": 0.0,
    "plan_coverage": 0.0,
    "freshness_recency": 0.0,
    "actionability_depth": 0.0
  },
  "critical_defects": ["string"],
  "slop_detected": ["exact sentence or claim to delete"],
  "missing_gaps": ["question the report still needs answered"],
  "fresh_queries": ["new search query for a gap"],
  "spot_checks": [{ "claim": "string", "url": "string", "result": "confirmed | not_found | contradicted" }],
  "rationale": "2–3 sentences"
}
```
