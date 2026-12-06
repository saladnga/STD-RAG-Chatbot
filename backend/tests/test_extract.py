"""The assess_risk tool: a strict schema over the model's symptoms, checked again in code."""

import json

import pytest

from triage.extract import ASSESS_RISK_TOOL, SYMPTOMS, features_from_report, report_from_arguments

ALL_UNKNOWN = {s: "unknown" for s in SYMPTOMS}


def test_schema_is_strict_and_requires_every_symptom():
    fn = json.loads(json.dumps(ASSESS_RISK_TOOL))["function"]  # as sent to the API
    assert fn["strict"] is True
    assert fn["parameters"]["required"] == SYMPTOMS
    assert fn["parameters"]["additionalProperties"] is False


def test_valid_arguments_become_a_report():
    args = json.dumps({**ALL_UNKNOWN, "dysuria": "yes", "itching": "no"})
    report = report_from_arguments(args)
    assert report["dysuria"] == "yes" and report["itching"] == "no"


@pytest.mark.parametrize("bad", [
    {k: v for k, v in ALL_UNKNOWN.items() if k != "fever"},  # a symptom missing
    {**ALL_UNKNOWN, "fever": "maybe"},  # an answer that isn't allowed
])
def test_invalid_arguments_are_refused(bad):
    with pytest.raises(ValueError):
        report_from_arguments(json.dumps(bad))


def test_only_yes_becomes_a_1_and_non_symptoms_stay_0():
    columns = ["age", "dysuria", "itching", "fever"]
    report = {**ALL_UNKNOWN, "dysuria": "yes", "itching": "no"}
    assert features_from_report(report, columns) == {"age": 0, "dysuria": 1, "itching": 0, "fever": 0}
