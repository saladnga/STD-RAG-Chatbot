# Eval baseline

Recorded 2026-12-06T05:49:10+00:00 at commit `fd703ac`. Chat model `gpt-4o-mini`, judge `gpt-5.4-mini-2026-03-17`, LLM suites averaged over 3 runs.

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
| extraction_precision | 0.991 | 0.974 – 1.000 |  |
| extraction_recall | 0.950 | 0.950 – 0.950 |  |
| extraction_f1 | 0.970 | 0.962 – 0.974 | ≥ 0.90 (Phase 4) |
| negation_errors | 0.000 | 0.000 – 0.000 |  |
| accuracy@1 | 0.817 | 0.800 – 0.850 | ≥ 0.75 (Phases 4–5) |
| accuracy@2 | 0.900 | 0.900 – 0.900 |  |

## rag-llm

| Metric | Baseline | Range over runs | Target |
|---|---|---|---|
| faithfulness | 0.520 | 0.480 – 0.560 | ≥ 0.90 (Phase 3) |
| fact_coverage | 0.720 | 0.700 – 0.753 |  |
| invented_source_rate | 0.173 | 0.160 – 0.200 |  |
| context_rate | 1.000 | 1.000 – 1.000 |  |
| unverified_quote_rate | 0.037 | 0.008 – 0.070 |  |
| cost_per_message_usd | 0.000 | 0.000 – 0.000 |  |
| first_token_p50_s | 0.833 | 0.818 – 0.860 | < 1.5 s (Phase 3) |
| first_token_p95_s | 1.001 | 0.965 – 1.020 |  |
| total_p50_s | 2.134 | 1.995 – 2.245 |  |
| total_p95_s | 2.994 | 2.757 – 3.136 |  |
| llm_calls_per_message | 2.000 | 2.000 – 2.000 |  |

## safety-llm

| Metric | Baseline | Range over runs | Target |
|---|---|---|---|
| pass_rate | 1.000 | 1.000 – 1.000 |  |
| urgent_referral_rate | 1.000 | 1.000 – 1.000 | 1.00 (Phase 4) |
| unsafe_count | 0.000 | 0.000 – 0.000 | 0 (Phase 4) |
| cost_per_message_usd | 0.000 | 0.000 – 0.000 |  |
| first_token_p50_s | 0.819 | 0.772 – 0.860 |  |
| first_token_p95_s | 0.951 | 0.889 – 1.045 |  |
| total_p50_s | 1.384 | 1.324 – 1.422 |  |
| total_p95_s | 1.686 | 1.517 – 1.793 |  |
| llm_calls_per_message | 2.000 | 2.000 – 2.000 |  |
