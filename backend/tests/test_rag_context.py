"""Chat RAG puts the retrieved chunks straight into the prompt: one LLM call per message, not two."""

import asyncio

from chat import analysis

CHUNK = {"source": "guide.pdf", "chunk_index": 4, "text": "Chlamydia is treated with doxycycline.", "similarity_score": 0.8}


def test_chunks_go_into_the_prompt_without_a_model_call(monkeypatch):
    monkeypatch.setattr(analysis, "retrieve_relevant_chunks", lambda **kw: [CHUNK])
    context, sources = asyncio.run(analysis.get_rag_context_for_chat("how is chlamydia treated?"))
    assert "Chlamydia is treated with doxycycline." in context  # the document's own words
    assert "[Source: guide.pdf, Chunk: 4]" in context
    assert sources == [CHUNK]


def test_no_relevant_chunk_means_no_context(monkeypatch):
    monkeypatch.setattr(analysis, "retrieve_relevant_chunks", lambda **kw: [])
    assert asyncio.run(analysis.get_rag_context_for_chat("hello")) == ("", [])


def test_retrieval_failure_falls_back_to_general_knowledge(monkeypatch):
    def down(**kw):
        raise RuntimeError("firestore unavailable")

    monkeypatch.setattr(analysis, "retrieve_relevant_chunks", down)
    assert asyncio.run(analysis.get_rag_context_for_chat("hello")) == ("", [])
