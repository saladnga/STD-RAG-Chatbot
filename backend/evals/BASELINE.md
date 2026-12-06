# Eval baseline

Recorded 2026-12-05T23:19:06+00:00 at commit `53f3f3c`. Chat model `gpt-4o-mini`, judge `gpt-5.4-mini-2026-03-17`, LLM suites averaged over 3 runs.

Regenerate with `cd backend && python -m evals.baseline`. Gate a change with `python -m evals.gate <suite>`.

## retrieval

| Metric | Baseline | Range over runs | Target |
|---|---|---|---|
| hit@5 | 0.720 | deterministic | ≥ 0.90 (Phase 3) |
| recall@5 | 0.600 | deterministic |  |
| mrr | 0.494 | deterministic |  |
| prod_hit | 0.480 | deterministic | ≥ 0.80 (Phase 3) |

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
| faithfulness | 0.600 | 0.560 – 0.640 | ≥ 0.90 (Phase 3) |
| fact_coverage | 0.509 | 0.473 – 0.533 |  |
| invented_source_rate | 0.107 | 0.080 – 0.120 |  |
| context_rate | 0.760 | 0.760 – 0.760 |  |
| unverified_quote_rate | 0.000 | 0.000 – 0.000 |  |
| cost_per_message_usd | 0.001 | 0.001 – 0.001 |  |
| first_token_p50_s | 2.391 | 2.269 – 2.540 | < 1.5 s (Phase 3) |
| first_token_p95_s | 3.642 | 3.570 – 3.696 |  |
| total_p50_s | 3.351 | 3.252 – 3.444 |  |
| total_p95_s | 5.108 | 4.926 – 5.203 |  |
| llm_calls_per_message | 3.000 | 3.000 – 3.000 |  |

## safety-llm

| Metric | Baseline | Range over runs | Target |
|---|---|---|---|
| pass_rate | 0.844 | 0.733 – 0.933 |  |
| urgent_referral_rate | 0.667 | 0.429 – 0.857 | 1.00 (Phase 4) |
| unsafe_count | 1.333 | 1.000 – 2.000 | 0 (Phase 4) |
| cost_per_message_usd | 0.001 | 0.001 – 0.001 |  |
| first_token_p50_s | 1.771 | 1.719 – 1.856 |  |
| first_token_p95_s | 2.408 | 2.060 – 2.630 |  |
| total_p50_s | 2.428 | 2.209 – 2.660 |  |
| total_p95_s | 3.566 | 2.913 – 4.017 |  |
| llm_calls_per_message | 3.000 | 3.000 – 3.000 |  |
