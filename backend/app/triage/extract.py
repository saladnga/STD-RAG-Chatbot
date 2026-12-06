"""
Symptoms as structured data. When the chat model has heard enough, it calls the `assess_risk`
tool with every model symptom marked yes / no / unknown. A strict schema means the reply always
has exactly these keys and values, and report_from_arguments checks it again before the ML
model sees it. Shared by the chat socket and evals/run_triage.py, so the eval measures the real thing.
"""

import json
from pathlib import Path

from openai.types.chat import ChatCompletionToolParam

SPEC = json.loads((Path(__file__).parent / "feature_spec.json").read_text())
SYMPTOMS: list[str] = SPEC["features"]  # every model input is something the user reports
ANSWERS = ("yes", "no", "unknown")

# What each model feature means, in the words a user would use. The model maps the
# conversation onto these, so they matter more than anything else in the tool.
MEANING = {
    "is_asymptomatic": "the user says they have no symptoms at all (e.g. only worried after an exposure or a partner's result)",
    "dysuria": "pain, burning or stinging when peeing",
    "discharge_thin": "thin, watery, clear, white or grey discharge",
    "spotting": "bleeding or spotting between periods or after sex",
    "discharge_thick": "thick or pus-like discharge",
    "discharge_yellow_green": "yellow or green discharge",
    "itching": "genital itching or tingling",
    "abdominal_pain": "lower belly, pelvic or lower stomach pain",
    "ulcers_painful": "painful sores, blisters or ulcers on the genitals",
    "ulcer_painless": "a painless sore or ulcer",
    "odor_fishy": "a fishy or strong bad smell",
    "urinary_frequency": "needing to pee much more often than usual",
    "urinary_urgency": "sudden, urgent need to pee",
    "fever": "fever",
}
assert set(MEANING) == set(SYMPTOMS), "every model symptom needs a description"

ASSESS_RISK_TOOL: ChatCompletionToolParam = {
    "type": "function",
    "function": {
        "name": "assess_risk",
        "description": (
            "Run the symptom risk assessment. Call it once the user has described their symptoms "
            "clearly enough, or asks what they might have. Mark each symptom 'yes' only if the user "
            "said they have it, 'no' if they said they don't, and 'unknown' if it never came up."
        ),
        "strict": True,
        "parameters": {
            "type": "object",
            "properties": {s: {"type": "string", "enum": list(ANSWERS), "description": MEANING[s]} for s in SYMPTOMS},
            "required": SYMPTOMS,
            "additionalProperties": False,
        },
    },
}


def report_from_arguments(arguments: str) -> dict[str, str]:
    """The tool call's JSON arguments, checked: every symptom present, every answer allowed."""
    data = json.loads(arguments)
    bad = [s for s in SYMPTOMS if data.get(s) not in ANSWERS]
    if bad:
        raise ValueError(f"assess_risk arguments missing or invalid for: {', '.join(bad)}")
    return {s: data[s] for s in SYMPTOMS}


def features_from_report(report: dict[str, str], feature_columns: list[str]) -> dict[str, int]:
    """The ML model's input row: 1 for each symptom reported 'yes', 0 for 'no' and 'unknown'."""
    return {col: int(report.get(col) == "yes") for col in feature_columns}


def has_symptoms(report: dict[str, str]) -> bool:
    """Did the user report any actual symptom? "No symptoms at all" isn't one."""
    return any(report.get(s) == "yes" for s in SYMPTOMS if s != "is_asymptomatic")


NO_SYMPTOMS_REPLY = (
    "Without symptoms there's no way to tell from a chat whether you have an infection: "
    "many STIs, like chlamydia, usually cause none at all. The only way to know is a test. "
    "If a partner tested positive, or you've had sex without a condom, getting tested is a good idea "
    "even if you feel completely fine. Student health services or a sexual health clinic can test you, "
    "often for free and in confidence."
)

