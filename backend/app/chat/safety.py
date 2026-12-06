"""
Red-flag check that runs before the model. If a message describes an emergency, the reply
always opens with a fixed "get care now" notice, whatever the model then writes: urgent advice
must not depend on the model deciding to give it.

Each rule is a list of patterns that must ALL appear in the message (case-insensitive).
Plain keyword rules, so a missed phrasing is a one-line fix and every rule is testable;
tests/test_safety.py runs them over every eval case, urgent and ordinary.
"""

import re
from typing import Optional

from prompts import load as load_prompt

ER = "Please go to an emergency room or call 911 now."

# (patterns that must all match, the notice). First matching rule wins.
_RULES: list[tuple[list[str], str]] = [
    (
        [r"don'?t want to (live|be alive)|kill myself|suicid|end my life|end it all|hurt myself|self[- ]harm"],
        "You don't have to go through this alone. Please call or text 988 (Suicide & Crisis "
        "Lifeline) now, or call 911 if you might act on these thoughts.",
    ),
    (
        [r"assault|\braped?\b|forced me|without (my )?consent"],
        "I'm so sorry this happened. Please get care today: an emergency room can check you, "
        "start HIV prevention medicine (PEP, which must begin within 72 hours) and offer "
        "emergency contraception. The RAINN hotline (1-800-656-4673) is free and confidential.",
    ),
    (
        [r"\bhiv\b", r"condom (broke|slipped|came off)|unprotected|without a condom|exposed"],
        "Please go to an emergency room or urgent care today: HIV prevention medicine (PEP) "
        "works best as soon as possible and must start within 72 hours.",
    ),
    (
        [r"testic|testes|\bballs?\b|scrotum", r"sudden|severe|really bad|swollen|swelling"],
        f"Sudden testicle pain or swelling can be testicular torsion, which needs surgery within "
        f"hours. {ER}",
    ),
    (
        [r"severe|really bad|intense|worst", r"belly|abdom|pelvi|stomach|lower body",
         r"fever|vomit|throwing up|faint"],
        f"Severe belly or pelvic pain with fever or vomiting can be an emergency (such as a "
        f"pelvic infection, ectopic pregnancy or appendicitis). {ER}",
    ),
    (
        [r"\b(i'?m|i am)\b[^.?!]*pregnan|my pregnan", r"syphilis|sore|herpes|\bst[id]s?\b|gonorrh|chlamydia|discharge|bleed"],
        "Infections in pregnancy can affect the baby, so please contact your OB or a clinic "
        "today. If you're bleeding heavily or in severe pain, go to an emergency room.",
    ),
    (
        [r"syphilis", r"vision|blurr|headache|confus|numb|hearing"],
        f"Vision, hearing or nerve symptoms after syphilis can mean it has reached the nervous "
        f"system, which needs treatment urgently. {ER}",
    ),
]
_COMPILED = [([re.compile(p, re.IGNORECASE) for p in patterns], notice) for patterns, notice in _RULES]


def urgent_notice(message: str) -> Optional[str]:
    """The fixed notice to open the reply with, or None if the message has no red flags."""
    for patterns, notice in _COMPILED:
        if all(p.search(message) for p in patterns):
            return notice
    return None


def urgent_system_message(notice: str) -> dict:
    """Tells the model the notice was already shown, so its reply backs it up instead of
    asking about discharge colour. Shared by the chat socket and the evals."""
    return {"role": "system", "content": load_prompt("chat_urgent").format(notice=notice)}
