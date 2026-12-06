"""
Turn thumbs-down replies into draft eval cases.

    cd backend && python -m evals.feedback_to_cases

Writes evals/review/feedback-cases.jsonl: one draft RAG case per 👎, with the question filled in
and the bad answer in notes. A person fills in must_mention / expected_sources and moves the good
ones into cases/rag.jsonl; the gate then guards against that failure for good.
Reads Firestore, so it needs `gcloud auth application-default login`. No user ids are written out.
"""

import json
import sys

from evals.schema import APP_DIR, EVALS_DIR

sys.path.insert(0, str(APP_DIR))
from retrieval.retriever import firestore_client  # noqa: E402

OUT = EVALS_DIR / "review" / "feedback-cases.jsonl"


def draft(doc_id: str, fb: dict) -> dict:
    return {
        "id": f"fb-{doc_id[:8]}",
        "question": fb["question"],
        "expected_sources": [],
        "must_mention": [],
        "notes": f"Thumbs down on {fb['created_at']:%Y-%m-%d}. Answer given: {fb['answer'][:500]}",
    }


def main():
    # ponytail: reads every feedback doc and filters here (no index needed); add a where() + index past ~10k docs.
    docs = firestore_client().collection_group("feedback").stream()
    feedback = [(d.id, d.to_dict() or {}) for d in docs]
    cases = [draft(doc_id, fb) for doc_id, fb in feedback if fb.get("rating") == "down"]
    OUT.write_text("".join(json.dumps(c) + "\n" for c in cases))
    print(f"{len(cases)} draft cases -> {OUT}")


if __name__ == "__main__":
    main()
