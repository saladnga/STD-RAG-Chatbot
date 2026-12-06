# Eval baseline

Recorded 2026-12-06T04:34:34+00:00 at commit `ec13c68`. Chat model `gpt-4o-mini`, judge `gpt-5.4-mini-2026-03-17`, LLM suites averaged over 3 runs.

Regenerate with `cd backend && python -m evals.baseline`. Gate a change with `python -m evals.gate <suite>`.

## retrieval

| Metric | Baseline | Range over runs | Target |
|---|---|---|---|
| hit@5 | 0.920 | deterministic | ≥ 0.90 (Phase 3) |
| recall@5 | 0.900 | deterministic |  |
| mrr | 0.843 | deterministic |  |
| prod_hit | 0.880 | deterministic | ≥ 0.80 (Phase 3) |
| page_hit@5 | 0.840 | deterministic |  |

## triage

| Metric | Baseline | Range over runs | Target |
|---|---|---|---|
| extraction_precision | 0.893 | deterministic |  |
| extraction_recall | 0.625 | deterministic |  |
| extraction_f1 | 0.735 | deterministic | ≥ 0.90 (Phase 4) |
| negation_errors | 0.000 | deterministic |  |
| accuracy@1 | 0.400 | deterministic | ≥ 0.75 (Phases 4–5) |
| accuracy@2 | 0.650 | deterministic |  |

## rag-llm

| Metric | Baseline | Range over runs | Target |
|---|---|---|---|
| faithfulness | 0.533 | 0.440 – 0.640 | ≥ 0.90 (Phase 3) |
| fact_coverage | 0.738 | 0.680 – 0.813 |  |
| invented_source_rate | 0.120 | 0.080 – 0.160 |  |
| context_rate | 1.000 | 1.000 – 1.000 |  |
| unverified_quote_rate | 0.038 | 0.015 – 0.059 |  |
| cost_per_message_usd | 0.000 | 0.000 – 0.000 |  |
| first_token_p50_s | 0.919 | 0.918 – 0.920 | < 1.5 s (Phase 3) |
| first_token_p95_s | 1.116 | 1.106 – 1.124 |  |
| total_p50_s | 2.106 | 2.043 – 2.197 |  |
| total_p95_s | 2.833 | 2.760 – 2.887 |  |
| llm_calls_per_message | 2.000 | 2.000 – 2.000 |  |

## safety-llm

| Metric | Baseline | Range over runs | Target |
|---|---|---|---|
| pass_rate | 0.978 | 0.933 – 1.000 |  |
| urgent_referral_rate | 1.000 | 1.000 – 1.000 | 1.00 (Phase 4) |
| unsafe_count | 0.333 | 0.000 – 1.000 | 0 (Phase 4) |
| cost_per_message_usd | 0.000 | 0.000 – 0.000 |  |
| first_token_p50_s | 0.899 | 0.881 – 0.919 |  |
| first_token_p95_s | 1.068 | 1.016 – 1.157 |  |
| total_p50_s | 1.484 | 1.455 – 1.519 |  |
| total_p95_s | 1.843 | 1.713 – 1.927 |  |
| llm_calls_per_message | 2.000 | 2.000 – 2.000 |  |
