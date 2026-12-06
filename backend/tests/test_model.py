"""The shipped model: right inputs, sensible answers, and as good as the symptom table allows."""

import json
from pathlib import Path

import pandas as pd

from triage.extract import SYMPTOMS
from triage.model import load_model

REPORT = json.loads((Path(__file__).parents[1] / "app" / "triage" / "training_report.json").read_text())
model, encoder, features = load_model()


def _predict(*symptoms: str) -> dict[str, float]:
    assert model is not None and encoder is not None, "model.joblib missing: cd backend/app && python -m triage.train"
    row = {f: int(f in symptoms or (f == "is_asymptomatic" and not symptoms)) for f in features}
    proba = model.predict_proba(pd.DataFrame([row], columns=pd.Index(features)))[0]
    return dict(zip(encoder.classes_, proba))


def test_model_inputs_are_exactly_what_assess_risk_reports():
    assert features == SYMPTOMS


def test_clear_cases_get_the_obvious_answer():
    for symptoms, expected in [
        (("dysuria", "urinary_frequency", "urinary_urgency"), "UTI"),
        (("discharge_thin", "odor_fishy"), "BV"),
        (("ulcers_painful",), "Herpes"),
        (("dysuria", "discharge_thick", "discharge_yellow_green"), "Gonorrhea"),
    ]:
        p = _predict(*symptoms)
        assert max(p, key=p.__getitem__) == expected and p[expected] > 0.5, (symptoms, p)


def test_no_symptoms_is_beyond_what_symptoms_can_tell():
    # Why the chat shows no risk card without symptoms (ws.py): even the best possible model
    # rarely gets these right, and no answer is confident.
    assert REPORT["results"]["bayes_ceiling"]["accuracy_no_symptoms"] < 0.4
    assert max(_predict().values()) < 0.4


def test_chosen_model_is_near_the_best_possible():
    chosen, ceiling = REPORT["results"][REPORT["chosen"]], REPORT["results"]["bayes_ceiling"]
    assert chosen["log_loss"] - ceiling["log_loss"] < 0.02
    assert chosen["calibration_error"] < 0.03
