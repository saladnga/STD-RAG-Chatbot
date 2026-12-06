"""
Chat business logic: the system prompt, RAG lookups (for regular chat and for a confirmed diagnosis), the ML prediction call, and the analysis prompt.
Kept separate from api/ws.py so the WebSocket handler only has to orchestrate these steps, not implement them.
"""

import asyncio
import logging
from typing import Optional, Dict, Tuple

import pandas as pd

from triage.knowledge_base import STD_KNOWLEDGE
from retrieval.retriever import build_grounded_context, retrieve_relevant_chunks
from retrieval.templates import format_citation
from triage.extract import features_from_report
from prompts import load as load_prompt

logger = logging.getLogger(__name__)


def build_system_prompt(user_profile: Optional[Dict]) -> str:
    """Build the personalized system prompt for a chat session"""
    base_prompt = load_prompt("chat_system")
    # Add user-specific context if available
    if user_profile:
        user_context = f"\n\nUser Context:"
        if user_profile.get("first_name"):
            user_context += f"\n- Name: {user_profile['first_name']}"
        if user_profile.get("gender"):
            gender = user_profile["gender"].lower()
            if gender in ["male", "man", "m"]:
                user_context += f"\n- Gender: Male (use he/him pronouns)"
            elif gender in ["female", "woman", "f"]:
                user_context += f"\n- Gender: Female (use she/her pronouns)"
            elif gender in ["non-binary", "nonbinary", "nb"]:
                user_context += f"\n- Gender: Non-binary (use they/them pronouns)"
            elif gender in ["transgender"]:
                user_context += (
                    f"\n- Gender: Transgender (ask for preferred pronouns if needed)"
                )
            elif gender in ["other"]:
                user_context += (
                    f"\n- Gender: Other (use they/them pronouns or ask for preference)"
                )
            elif gender in ["prefer-not-to-say"]:
                user_context += (
                    f"\n- Gender: Prefer not to specify (use gender-neutral language)"
                )
            else:
                user_context += (
                    f"\n- Gender: {user_profile['gender']} (use appropriate pronouns)"
                )
        if user_profile.get("year_in_school"):
            user_context += f"\n- Academic Level: {user_profile['year_in_school']}"
        if user_profile.get("date_of_birth"):
            from datetime import datetime

            try:
                birth_date = datetime.strptime(
                    user_profile["date_of_birth"], "%Y-%m-%d"
                )
                age = datetime.now().year - birth_date.year
                user_context += f"\n- Age: ~{age} years old"
            except:
                pass

        base_prompt += user_context

    full_prompt = base_prompt + load_prompt("chat_rules")

    return full_prompt


def build_rag_system_message(rag_context: str) -> str:
    """The system message that tells the chat model to answer from retrieved documents and cite them.
    Shared by the chat socket and the evals, so the evals test exactly what users get."""
    return load_prompt("chat_rag_context").format(rag_context=rag_context)


def _document_context(chunks: list) -> str:
    """The retrieved chunks themselves, each under its citation, for the chat model to answer from."""
    citations = "; ".join(format_citation(c["source"], c["chunk_index"]) for c in chunks)
    return (
        f"\n\nMEDICAL DOCUMENT CONTEXT:\n{build_grounded_context(chunks, include_relevance=False)}"
        f"\n\nCITATIONS TO USE: {citations}"
        "\n\nIMPORTANT: This information comes from medical documents and MUST be cited when used!"
    )


SOURCES_HEADING = "\n\n**Sources:**\n"


def sources_list(chunks: list) -> str:
    """The backend-built "Sources" footer: one line per file, with the pages used, top 3 files."""
    pages: Dict[str, list] = {}
    for c in chunks:
        found = pages.setdefault(c.get("source", "Medical Literature"), [])
        if c.get("page") and c["page"] not in found:
            found.append(c["page"])
    lines = [
        f"{i}. {name}" + (f", p. {', '.join(map(str, sorted(p)))}" if p else "")
        for i, (name, p) in enumerate(list(pages.items())[:3], 1)
    ]
    return SOURCES_HEADING + "\n".join(lines) if lines else ""


async def get_rag_context_for_chat(message_content: str) -> Tuple[str, list]:
    """
    Retrieve the chunks relevant to a chat message, formatted for prompt injection.
    Returns (context_text, chunks) - the chunks are for the caller to build a deterministic
    source list from (real filenames, not the model's self-reported citation).
    The chunks go straight into the chat prompt: no separate model call summarises them first.
    """
    try:
        chunks = await asyncio.to_thread(retrieve_relevant_chunks, query=message_content, max_results=3)
    except Exception as e:
        logger.warning(f"RAG retrieval failed: {e}")
        return "", []
    if not chunks:
        return "", []  # nothing relevant enough: answer from general knowledge
    return _document_context(chunks), chunks


async def run_ml_prediction(
    report: Dict[str, str],
    model,
    label_encoder,
    feature_columns
) -> Tuple[str, float, Dict]:
    """Run the XGBoost prediction on the symptoms the model reported through assess_risk."""
    feature_dict = features_from_report(report, feature_columns)
    feature_df = pd.DataFrame([feature_dict], columns=feature_columns)
    prediction_probability = await asyncio.to_thread(model.predict_proba, feature_df)
    prediction_class = await asyncio.to_thread(model.predict, feature_df)
    prediction_class_name = label_encoder.inverse_transform(prediction_class)[0]
    class_probability = dict(
        zip(label_encoder.classes_, prediction_probability[0].tolist())
    )
    confidence = class_probability[prediction_class_name] * 100
    return prediction_class_name, confidence, class_probability


async def get_rag_context_for_diagnosis(
    prediction_class_name: str, symptoms_text: str
) -> Tuple[str, list, str, Dict]:
    """
    Retrieve RAG context for the predicted condition, falling back to the built-in knowledge base when no real document chunks are found.
    Returns (medical_info, rag_sources, context_source, primary_info).
    """
    rag_query = f"What is {prediction_class_name}? Symptoms, treatment, causes, and medical information about {prediction_class_name}. User symptoms: {symptoms_text}"

    logger.debug(f"\nATTEMPTING RAG RETRIEVAL")
    logger.debug(f"Query: '{rag_query}'")
    logger.debug(f"Predicted condition: {prediction_class_name}")

    rag_sources = await asyncio.to_thread(retrieve_relevant_chunks, query=rag_query, max_results=5)
    primary_info = STD_KNOWLEDGE.get(prediction_class_name, {})

    if rag_sources:
        medical_info = f"RAG-Retrieved Information:{_document_context(rag_sources)}"
        context_source = "RAG Documents"
    else:
        # No document chunk is relevant enough: use the built-in facts, and the prompt says so.
        context_source = "Built-in Knowledge Base"
        medical_info = f"""
        - Description: {primary_info.get('description', '')}
        - Common symptoms: {', '.join(primary_info.get('symptoms', [])[:4])}
        - Treatment: {primary_info.get('treatment', '')}
        - Urgency: {primary_info.get('urgency', 'moderate')}
        """

    return medical_info, rag_sources, context_source, primary_info


def build_analysis_prompt(
    prediction_class_name: str,
    confidence: float,
    context_source: str,
    medical_info: str,
    rag_sources: list,
    primary_info: Dict,
) -> str:
    """Build the analysis prompt summarizing the ML prediction and medical context for GPT."""
    logger.debug(f"GENERATING GPT RESPONSE")
    logger.debug(f"Context Source: {context_source}")
    logger.debug(f"ML Prediction: {prediction_class_name} ({confidence:.1f}%)")

    sources = f"SOURCES: {', '.join(source.get('source', 'Unknown') for source in rag_sources)}" if rag_sources else ""
    return load_prompt("chat_analysis").format(
        prediction=primary_info.get("full_name", prediction_class_name),
        confidence=f"{confidence:.1f}",
        context_source=context_source,
        medical_info=medical_info,
        sources=sources,
    )
