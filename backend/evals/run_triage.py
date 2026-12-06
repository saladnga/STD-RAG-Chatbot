"""
Score symptom extraction and condition prediction against evals/cases/triage.jsonl.

    cd backend && python -m evals.run_triage [--runs N]

Extraction is the real one: the chat model (same system prompt) is made to call the assess_risk
tool on the case's messages, and its answer goes through the same checks and ML model as in chat.
Needs the OpenAI key in app/.env. Costs well under a cent per run. Answers vary a little run to
run, so CI averages 3 runs, like the other LLM suites.
"""

import json
import sys
from datetime import datetime, timezone
from statistics import mean

import pandas as pd

from evals.metrics import precision_recall_f1
from evals.schema import APP_DIR, EVALS_DIR, known_symptoms, load_cases

sys.path.insert(0, str(APP_DIR))
from config import settings  # noqa: E402
from llm import DEFAULT_CHAT_MODEL, sync_client  # noqa: E402
from chat.analysis import build_system_prompt  # noqa: E402
from triage.extract import ASSESS_RISK_TOOL, features_from_report, has_symptoms, report_from_arguments  # noqa: E402
from triage.model import load_model  # noqa: E402

RESULTS_PATH = EVALS_DIR / "results" / "triage-latest.json"


def extract(client, turns: list[str]) -> dict[str, str]:
    """What the chat model reports through assess_risk for these user messages."""
    messages = [{"role": "system", "content": build_system_prompt(None)}]
    messages += [{"role": "user", "content": turn} for turn in turns]
    response = client.chat.completions.create(
        model=DEFAULT_CHAT_MODEL,
        messages=messages,
        temperature=0.7,  # as in chat
        tools=[ASSESS_RISK_TOOL],
        tool_choice={"type": "function", "function": {"name": "assess_risk"}},
    )
    return report_from_arguments(response.choices[0].message.tool_calls[0].function.arguments)


def run_once(client, model, label_encoder, feature_columns) -> dict:
    symptoms = known_symptoms()
    rows = []
    totals = {"tp": 0, "fp": 0, "fn": 0}
    for case in load_cases("triage"):
        report = extract(client, case.turns)
        features = features_from_report(report, feature_columns)
        extracted = {name for name in symptoms if features.get(name) == 1}
        expected = set(case.expected_symptoms)

        tp, fp, fn = len(extracted & expected), len(extracted - expected), len(expected - extracted)
        totals["tp"] += tp
        totals["fp"] += fp
        totals["fn"] += fn

        probabilities = model.predict_proba(pd.DataFrame([features], columns=pd.Index(feature_columns)))[0]
        ranked = [label_encoder.classes_[i] for i in probabilities.argsort()[::-1]]
        # No symptoms: the app shows no prediction, only "get tested" (see ws.py), so there's nothing to score.
        shown = has_symptoms(report)

        rows.append(
            {
                "id": case.id,
                "expected": case.expected_condition,
                "predicted": ranked[0] if shown else "(test advised)",
                "confidence": round(float(probabilities.max()), 3) if shown else None,
                "correct@1": ranked[0] == case.expected_condition if shown else None,
                "correct@2": case.expected_condition in ranked[:2] if shown else None,
                "missed": sorted(expected - extracted),
                "extra": sorted(extracted - expected),
                "negation_errors": sorted(extracted & set(case.absent_symptoms)),
            }
        )

    precision, recall, f1 = precision_recall_f1(**totals)
    summary = {
        "extraction_precision": precision,
        "extraction_recall": recall,
        "extraction_f1": f1,
        "negation_errors": sum(len(r["negation_errors"]) for r in rows),
        # Over the cases where the app shows a prediction.
        "accuracy@1": mean(r["correct@1"] for r in rows if r["correct@1"] is not None),
        "accuracy@2": mean(r["correct@2"] for r in rows if r["correct@2"] is not None),
    }

    print(f"{'case':<8} {'expected':<10} {'predicted':<10} {'conf':>5}  missed / extra")
    for r in rows:
        mark = "" if r["correct@1"] is not False else "  <-- wrong"
        gaps = ", ".join([f"-{m}" for m in r["missed"]] + [f"+{e}" for e in r["extra"]])
        print(f"{r['id']:<8} {r['expected']:<10} {r['predicted']:<14} {r['confidence'] or '':>5}  {gaps}{mark}")
    return {"summary": summary, "cases": rows}


def main(runs: int = 1, client=None):
    model, label_encoder, feature_columns = load_model()
    if model is None or label_encoder is None:
        raise SystemExit("app/triage/model.joblib could not be loaded; train it first: cd backend/app && python triage/model.py")
    client = client or sync_client(settings.openai_api_key)

    print(f"\n== triage x{runs} (extraction: {DEFAULT_CHAT_MODEL} via assess_risk) ==")
    results = [run_once(client, model, label_encoder, feature_columns) for _ in range(runs)]
    summary = {metric: mean(r["summary"][metric] for r in results) for metric in results[0]["summary"]}
    print(f"\n{len(results[0]['cases'])} cases x {runs} runs")
    for name, value in summary.items():
        print(f"  {name:<21} {value:.3f}")

    result = {
        "run_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "chat_model": DEFAULT_CHAT_MODEL,
        "runs": runs,
        "summary": summary,
        "cases": [dict(case, run=i + 1) for i, r in enumerate(results) for case in r["cases"]],
    }
    RESULTS_PATH.parent.mkdir(exist_ok=True)
    RESULTS_PATH.write_text(json.dumps(result, indent=2))
    return result


if __name__ == "__main__":
    args = sys.argv[1:]
    main(runs=int(args[args.index("--runs") + 1]) if "--runs" in args else 1)
