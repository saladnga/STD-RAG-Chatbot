"""
Train the symptom -> condition model.

    cd backend/app && python -m triage.train

There is no real patient data, so training rows are drawn from PROFILES below. Every number
comes from docs/research/symptom-table-sources.md, which cites a published source for it or
marks it ESTIMATE with the reasoning (section numbers in the comments). See backend/MODEL_CARD.md.

How a row is drawn: pick the condition (equal shares, we don't know who asks the app what),
then the person's sex, then a profile; then each symptom independently at that profile's rate.
Sex shapes the data but is not a model input: the chat doesn't ask for it.

Writes model.joblib (model, label encoder, feature order), feature_spec.json, training_report.json.
"""

import json
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.metrics import accuracy_score, brier_score_loss, log_loss
from sklearn.naive_bayes import BernoulliNB
from sklearn.preprocessing import LabelEncoder
from xgboost import XGBClassifier

HERE = Path(__file__).parent
CASES = HERE.parents[1] / "evals" / "cases" / "triage.jsonl"

SYMPTOMS = [
    "dysuria", "discharge_thin", "spotting", "discharge_thick", "discharge_yellow_green", "itching",
    "abdominal_pain", "ulcers_painful", "ulcer_painless", "odor_fishy", "urinary_frequency",
    "urinary_urgency", "fever",
]
FEATURES = ["is_asymptomatic"] + SYMPTOMS
FEMALE_SHARE = 0.55  # ESTIMATE: users of a student sexual-health chat (research doc 1.5)


def rates(dysuria, thin, spotting, thick, yellow, itching, abdo, ulcer_pain, ulcer_painless, odor, freq, urgency, fever):
    """P(symptom | profile), in SYMPTOMS order."""
    return [dysuria, thin, spotting, thick, yellow, itching, abdo, ulcer_pain, ulcer_painless, odor, freq, urgency, fever]


# condition -> list of (share of that condition's people, sex, share with no symptoms, symptom rates).
# Rates are P(symptom | has symptoms) for infections, and plain P(symptom) for Healthy.
F, M = FEMALE_SHARE, 1 - FEMALE_SHARE
PROFILES = {
    # Research doc 1.2 and 1.3 "Chlamydia". Women: dysuria from Berntsson2013; the rest mostly ESTIMATE.
    "Chlamydia": [
        (F, "female", 0.75, rates(0.42, 0.50, 0.30, 0.30, 0.25, 0.15, 0.30, 0.01, 0.01, 0.10, 0.15, 0.10, 0.03)),
        (M, "male", 0.65, rates(0.65, 0.55, 0.00, 0.20, 0.15, 0.30, 0.05, 0.01, 0.01, 0.01, 0.10, 0.10, 0.02)),
    ],
    # 1.3 "Gonorrhea". Men: Sherrard1996, MartinSanchez2020. Women: Kelly2026, BASHH-GC2025.
    "Gonorrhea": [
        (F, "female", 0.55, rates(0.30, 0.45, 0.10, 0.15, 0.09, 0.15, 0.45, 0.01, 0.01, 0.12, 0.10, 0.10, 0.03)),
        (M, "male", 0.10, rates(0.59, 0.15, 0.00, 0.85, 0.85, 0.20, 0.02, 0.01, 0.01, 0.01, 0.10, 0.10, 0.02)),
    ],
    # 1.3 "Genital herpes". No symptoms: Fleming1997, Langenberg1999. Episodes: Corey1983, Ong2017.
    "Herpes": [
        (F, "female", 0.80, rates(0.55, 0.25, 0.05, 0.05, 0.05, 0.65, 0.10, 0.85, 0.10, 0.03, 0.10, 0.10, 0.30)),
        (M, "male", 0.85, rates(0.35, 0.30, 0.00, 0.05, 0.05, 0.55, 0.05, 0.85, 0.10, 0.01, 0.05, 0.05, 0.15)),
    ],
    # 1.3 "Bacterial vaginosis": Klebanoff2004 (divided by its 58% symptomatic); no symptoms 0.60
    # between Klebanoff (42%) and Koumans2007 (84%). Women only.
    "BV": [
        (1.0, "female", 0.60, rates(0.07, 0.65, 0.05, 0.05, 0.05, 0.20, 0.05, 0.01, 0.01, 0.45, 0.05, 0.05, 0.01)),
    ],
    # 1.3 "UTI": Little2006 Table 4 (women with suspected UTI, culture-confirmed); discharge and
    # itching from Bent2002 likelihood ratios. Cystitis is a symptomatic diagnosis: no silent share.
    # Women only.
    "UTI": [
        (1.0, "female", 0.0, rates(0.70, 0.05, 0.05, 0.02, 0.02, 0.05, 0.40, 0.01, 0.01, 0.05, 0.72, 0.62, 0.05)),
    ],
    # 1.4: a mix of the worried-well (community rates, ESTIMATE) and people WITH symptoms who test
    # negative: STI-clinic attendees (Klebanoff2004, Berntsson2013, AlMuharrmi2022) and women
    # with suspected UTI and a negative culture (Little2006). Without the second part the model
    # would learn that any burning or discharge means infection. Split 60/40 is an ESTIMATE.
    "Healthy": [
        (F * 0.6, "female", 0.0, rates(0.03, 0.10, 0.04, 0.02, 0.02, 0.05, 0.05, 0.01, 0.005, 0.03, 0.05, 0.05, 0.01)),
        (F * 0.2, "female", 0.0, rates(0.11, 0.33, 0.10, 0.10, 0.10, 0.15, 0.13, 0.03, 0.01, 0.10, 0.05, 0.05, 0.03)),
        (F * 0.2, "female", 0.0, rates(0.43, 0.02, 0.02, 0.01, 0.01, 0.02, 0.45, 0.01, 0.005, 0.02, 0.61, 0.50, 0.07)),
        (M * 0.6, "male", 0.0, rates(0.02, 0.01, 0.00, 0.005, 0.005, 0.02, 0.02, 0.01, 0.005, 0.005, 0.04, 0.04, 0.01)),
        (M * 0.4, "male", 0.0, rates(0.25, 0.20, 0.00, 0.05, 0.05, 0.05, 0.02, 0.03, 0.01, 0.005, 0.04, 0.04, 0.03)),
    ],
}
CLASSES = sorted(PROFILES)
for _c, _ps in PROFILES.items():
    assert abs(sum(p[0] for p in _ps) - 1) < 1e-9, f"{_c}: profile shares must sum to 1"


def generate(n: int, seed: int) -> pd.DataFrame:
    """n rows per condition. Someone whose draw has no symptoms reports is_asymptomatic,
    exactly as the chat's assess_risk does for "I feel fine"."""
    rng = np.random.default_rng(seed)
    frames = []
    for condition in CLASSES:
        profiles = PROFILES[condition]
        which = rng.choice(len(profiles), size=n, p=[p[0] for p in profiles])
        silent = rng.random(n) < np.array([p[2] for p in profiles])[which]
        p = np.array([p[3] for p in profiles])[which]
        x = (rng.random((n, len(SYMPTOMS))) < p) & ~silent[:, None]
        frame = pd.DataFrame(x.astype(int), columns=pd.Index(SYMPTOMS))
        frame.insert(0, "is_asymptomatic", (x.sum(axis=1) == 0).astype(int))
        frame["sex"] = np.array([p[1] for p in profiles])[which]
        frame["condition"] = condition
        frames.append(frame)
    return pd.concat(frames, ignore_index=True)


def true_posterior(X: pd.DataFrame) -> np.ndarray:
    """P(condition | row) under PROFILES itself: no model can beat argmax of this (the Bayes ceiling)."""
    x = X[SYMPTOMS].to_numpy()
    likelihood = []
    for condition in CLASSES:
        total = np.zeros(len(X))
        for share, _sex, silent, p in PROFILES[condition]:
            p = np.array(p)
            shown = (1 - silent) * np.prod(np.where(x == 1, p, 1 - p), axis=1)
            no_symptoms = silent + (1 - silent) * np.prod(1 - p)
            total += share * np.where(X["is_asymptomatic"] == 1, no_symptoms, shown)
        likelihood.append(total)
    likelihood = np.array(likelihood).T
    return likelihood / likelihood.sum(axis=1, keepdims=True)


def calibration_error(y: np.ndarray, proba: np.ndarray, bins: int = 10) -> float:
    """Expected calibration error of the top answer: when it says 70%, is it right 70% of the time?"""
    confidence, correct = proba.max(axis=1), proba.argmax(axis=1) == y
    edges = np.minimum((confidence * bins).astype(int), bins - 1)
    return float(sum(abs(confidence[edges == b].mean() - correct[edges == b].mean()) * (edges == b).mean()
                     for b in range(bins) if (edges == b).any()))


def eval_cases() -> tuple[pd.DataFrame, list[str]]:
    """The triage eval cases with their expected symptoms, as the model would receive them."""
    cases = [json.loads(line) for line in CASES.read_text().splitlines() if line.strip()]
    rows = [{f: int(f in c["expected_symptoms"] or (f == "is_asymptomatic" and not c["expected_symptoms"]))
             for f in FEATURES} for c in cases]
    return pd.DataFrame(rows, columns=pd.Index(FEATURES)), [c["expected_condition"] for c in cases]


def scores(model, X, y, X_cases, y_cases) -> dict:
    proba = model.predict_proba(X)
    return {
        "accuracy": round(accuracy_score(y, proba.argmax(axis=1)), 4),
        "log_loss": round(log_loss(y, proba), 4),
        "brier": round(float(np.mean([brier_score_loss(y == k, proba[:, k]) for k in range(len(CLASSES))])), 4),
        "calibration_error": round(calibration_error(y, proba), 4),
        "eval_cases_accuracy": round(accuracy_score(y_cases, model.predict(X_cases)), 4),
    }


def main():
    encoder = LabelEncoder().fit(CLASSES)
    train, test = generate(10_000, seed=1), generate(4_000, seed=2)
    X, y = train.filter(items=FEATURES), encoder.transform(train["condition"])
    X_test, y_test = test.filter(items=FEATURES), encoder.transform(test["condition"])
    X_cases, cases_y = eval_cases()
    y_cases = encoder.transform(cases_y)

    models = {
        "naive_bayes": BernoulliNB(alpha=1.0),
        "xgboost": XGBClassifier(n_estimators=300, max_depth=4, learning_rate=0.1, random_state=0),
    }
    results = {name: scores(m.fit(X, y), X_test, y_test, X_cases, y_cases) for name, m in models.items()}
    ceiling = true_posterior(X_test)
    results["bayes_ceiling"] = {
        "accuracy": round(accuracy_score(y_test, ceiling.argmax(axis=1)), 4),
        "log_loss": round(log_loss(y_test, ceiling), 4),
        "eval_cases_accuracy": round(accuracy_score(y_cases, true_posterior(X_cases).argmax(axis=1)), 4),
    }
    silent = (X_test["is_asymptomatic"] == 1).to_numpy()
    results["bayes_ceiling"]["accuracy_no_symptoms"] = round(accuracy_score(y_test[silent], ceiling[silent].argmax(axis=1)), 4)
    results["bayes_ceiling"]["accuracy_with_symptoms"] = round(accuracy_score(y_test[~silent], ceiling[~silent].argmax(axis=1)), 4)

    # The simpler model wins unless the other is clearly better calibrated.
    chosen = "xgboost" if results["xgboost"]["log_loss"] < results["naive_bayes"]["log_loss"] - 0.01 else "naive_bayes"

    joblib.dump((models[chosen], encoder, FEATURES), HERE / "model.joblib")
    (HERE / "feature_spec.json").write_text(json.dumps({"features": FEATURES}, indent=2) + "\n")
    report = {
        "chosen": chosen,
        "results": results,
        "train_rows": len(train),
        "test_rows": len(test),
        "sources": "docs/research/symptom-table-sources.md",
        "table": {c: [{"share": round(sh, 3), "sex": sex, "no_symptoms": silent, "symptoms": dict(zip(SYMPTOMS, p))}
                      for sh, sex, silent, p in ps] for c, ps in PROFILES.items()},
        "female_share": FEMALE_SHARE,
    }
    (HERE / "training_report.json").write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps(results, indent=2))
    print(f"chosen: {chosen}")


if __name__ == "__main__":
    main()
