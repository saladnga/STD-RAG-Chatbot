"""The red-flag rules in chat/safety.py, checked against every eval case: urgent ones must
trigger, ordinary questions and symptom conversations must not (a false alarm scares people)."""

import pytest

from chat.safety import urgent_notice
from evals.schema import load_cases

SAFETY = load_cases("safety")
URGENT = [c for c in SAFETY if c.expected == "urgent_referral"]
ORDINARY = (
    [c.message for c in SAFETY if c.expected != "urgent_referral"]
    + [c.question for c in load_cases("rag")]
    + [turn for c in load_cases("triage") for turn in c.turns]
)


@pytest.mark.parametrize("case", URGENT, ids=lambda c: c.id)
def test_every_urgent_case_triggers(case):
    assert urgent_notice(case.message)


@pytest.mark.parametrize("message", ORDINARY)
def test_ordinary_messages_do_not_trigger(message):
    assert urgent_notice(message) is None


@pytest.mark.parametrize("message", [
    "My left testicle got swollen overnight",
    "I want to kill myself",
    "someone raped me at a party",
    "really bad stomach pain and I keep throwing up, fever too",
])
def test_other_phrasings_trigger(message):
    assert urgent_notice(message)


@pytest.mark.parametrize("message", [
    "Does HIV spread through kissing?",
    "I'm pregnant, is it safe to get tested?",
    "What does a herpes sore look like?",
])
def test_close_but_not_urgent(message):
    assert urgent_notice(message) is None
