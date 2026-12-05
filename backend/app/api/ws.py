"""
The live chat WebSocket endpoint. Orchestrates: auth, session load/create, streaming a GPT reply (RAG-grounded when relevant), and - when the model signals it has enough information - running the ML prediction and a second, diagnosis-specific reply. The actual logic for each step lives in chat/analysis.py; session/message persistence lives in store.py.
"""

import re
import logging
from typing import Optional
from openai import AsyncOpenAI
from fastapi import WebSocket, WebSocketDisconnect, APIRouter, Query
from pydantic import BaseModel, ValidationError
import asyncio
import limits
from api.frames import Auth, Delta, Done, Error, Message, Notice, Session, Stop, client_frame
from llm import async_client, DEFAULT_CHAT_MODEL
from api.deps import DAILY_LIMIT_NOTICE, limiter, verify_user_token
from config import settings

from store import (
    get_or_create_session,
    load_chat_history,
    save_message,
    update_session_title,
    get_user_openai_settings,
    get_profile,
    use_daily_message,
)
from api.profile import DEFAULT_CUSTOM_MODEL, ALLOWED_CUSTOM_MODELS
from triage.model import load_feature_spec
from chat.safety import urgent_notice, urgent_system_message
from chat.analysis import (
    build_system_prompt,
    build_rag_system_message,
    get_rag_context_for_chat,
    run_ml_prediction,
    get_rag_context_for_diagnosis,
    build_analysis_prompt,
)

logger = logging.getLogger(__name__)

openai_client = async_client(api_key=settings.openai_api_key)

# Keyed by session_id while a WebSocket is open - in-memory, single-process only
active_connections = {}

router = APIRouter(prefix="/ws", tags=["WebSocket Chat"])

MAX_MESSAGE_LENGTH = 2000  # ~400-500 words
CHAT_RATE_LIMIT = limits.parse("20/minute")

# No personal key: app's key, cheapest model. Personal key: their key, their chosen model (see auth.py's /openai-key, which owns ALLOWED_CUSTOM_MODELS).
DEFAULT_MODEL = DEFAULT_CHAT_MODEL

AUTH_TIMEOUT_S = 10  # the browser sends its auth frame right after connecting
SORRY = "Sorry, something went wrong on our side. Please try again."
# Keepalive: uvicorn sends WebSocket protocol pings every 20s (browsers answer on their own),
# so a slow reply never leaves the connection silent long enough for a proxy to drop it.


async def _send(websocket: WebSocket, frame: BaseModel):
    await websocket.send_text(frame.model_dump_json())


async def _send_notice(websocket: WebSocket, text: str):
    """A short message that is a complete reply on its own."""
    await _send(websocket, Notice(text=text))


async def _process_user_message(
    websocket: WebSocket,
    sent: list[str],
    user_input: str,
    current_session_id: str,
    user_id: str,
    messages: dict,
    model,
    label_encoder,
    chat_client: AsyncOpenAI,
    chat_model: str,
):
    """One user message end to end: RAG lookup, the first GPT reply
    (streamed live unless it's an ANALYZE: trigger), and - when triggered -
    the ML prediction plus a diagnosis-specific second reply.
    Every piece sent to the browser is also appended to `sent`, so a Stop can save what was shown."""

    async def send_delta(text: str):
        sent.append(text)
        await _send(websocket, Delta(text=text))
    # Append user message to DB and in-memory messages list
    await save_message(current_session_id, user_id, "user", user_input)

    # First message of a new session: title it from what the user actually asked
    if active_connections[current_session_id]["message_count"] == 0:
        words = user_input.strip().split()
        title_word_limit = 6
        title = " ".join(words[:title_word_limit])
        if len(words) > title_word_limit:
            title += "…"
        if title:
            await update_session_title(user_id, current_session_id, title)

    messages["messages"].append({"role": "user", "content": user_input})

    # First try to get RAG context for the user's question
    message_content = user_input.strip()
    rag_context, rag_sources_for_chat = await get_rag_context_for_chat(message_content)

    # Add system context if we have RAG information
    enhanced_messages = messages["messages"].copy()
    if rag_context:
        enhanced_messages.insert(-1, {"role": "system", "content": build_rag_system_message(rag_context)})

    # Red flags (assault, possible torsion, severe pain with fever...): the fixed notice goes out
    # first, before the model says anything, and is saved as part of the reply.
    preface = ""
    notice = urgent_notice(message_content)
    if notice:
        preface = f"**{notice}**\n\n"
        await send_delta(preface)
        enhanced_messages.insert(-1, urgent_system_message(notice))

    # Stream OpenAI GPT response
    ANALYSIS_TRIGGER = "ANALYZE:"
    analysis_will_trigger = False  # Initialize
    try:
        # The OpenAI client expects a list of message dicts
        res = await chat_client.chat.completions.create(
            model=chat_model,
            messages=enhanced_messages,
            temperature=0.7,
            stream=True,
        )

        ai_response = ""
        streaming_live = False
        async for chunk in res:
            if chunk.choices[0].delta.content is not None:
                content = chunk.choices[0].delta.content
                ai_response += content

                if streaming_live:
                    # Already committed to showing this reply - relay
                    # each piece to the user as it arrives.
                    await send_delta(content)
                elif len(ai_response) >= len(ANALYSIS_TRIGGER):
                    # Enough buffered to know for sure if this starts
                    # with "ANALYZE:" - decide once, then either relay
                    # live or keep buffering silently.
                    if not ai_response.startswith(ANALYSIS_TRIGGER):
                        streaming_live = True
                        await send_delta(ai_response)
            # Check if streaming is complete
            if chunk.choices[0].finish_reason is not None:
                break

        analysis_will_trigger = ai_response.startswith(ANALYSIS_TRIGGER) and not preface

        # Only send response to frontend if analysis won't be triggered
        if not analysis_will_trigger:
            if preface and ai_response.startswith(ANALYSIS_TRIGGER):
                # Urgent replies never go to analysis; drop the stray trigger word.
                ai_response = ai_response[len(ANALYSIS_TRIGGER):].lstrip()
            if not streaming_live:
                # Short enough to never cross the live-relay threshold - send it now, one-shot.
                if ai_response.strip():
                    await send_delta(ai_response)
                else:
                    fallback = "I'm here if you'd like to share more or ask a question."
                    await send_delta(fallback)
                    ai_response = fallback

            # A real, backend-built citation list from what was
            # actually retrieved - this reply streamed live, so an
            # inline [Source: ...] the model wrote itself can't be
            # verified/stripped before it's already sent (see
            # build_system_prompt's rule #7 for the prompt-side half
            # of this defense). This block is always accurate even
            # if the model's own inline citation wasn't.
            if rag_sources_for_chat:
                # Multiple retrieved chunks often share one source
                # PDF - list each filename once, not once per chunk.
                filenames = []
                for source in rag_sources_for_chat:
                    filename = source.get(
                        "source", source.get("filename", "Medical Literature")
                    )
                    if filename not in filenames:
                        filenames.append(filename)
                sources_text = "\n\n**Sources:**\n" + "\n".join(
                    f"{i}. {name}" for i, name in enumerate(filenames[:3], 1)
                )
                await send_delta(sources_text)
                ai_response += sources_text

            await _send(websocket, Done())
        else:
            # Analysis will be triggered, so don't send regular response
            logger.debug(
                "Analysis will be triggered - skipping regular response display"
            )

    except Exception:
        logger.exception("Chat reply failed")
        await _send_notice(websocket, SORRY)
        return

    # Use the analysis check we did earlier
    analysis_triggered = analysis_will_trigger

    # Only save regular response if analysis won't be triggered (analysis will save its own comprehensive response)
    ai_response = preface + ai_response
    if not analysis_triggered:
        await save_message(current_session_id, user_id, "assistant", ai_response)

    # Trigger analysis if GPT signal readiness
    if analysis_triggered:
        # Check if model is available
        if not model or not label_encoder:
            await _send_notice(
                websocket,
                "Symptom analysis is unavailable right now. Please try again later.",
            )
            return

        # Combine user message into symptom text
        symptom_text = " ".join(
            [msg["content"] for msg in messages["messages"] if msg["role"] == "user"]
        )

        # Run ML-based prediction
        feature_columns = getattr(websocket.app.state, "feature_columns", None)
        if not feature_columns:
            # Fallback: load from feature specification
            feature_columns = load_feature_spec() or []
            if not feature_columns:
                logger.error("Model feature columns missing; cannot run analysis")
                await _send_notice(
                    websocket,
                    "Symptom analysis is unavailable right now. Please try again later.",
                )
                return

        prediction_class_name, confidence, class_probability = await run_ml_prediction(
            symptom_text, model, label_encoder, feature_columns
        )

        symptoms_text = " ".join(
            [
                msg["content"]
                for msg in messages["messages"][-5:]
                if msg["role"] == "user"
            ]
        )
        medical_info, rag_sources, context_source, primary_info = (
            await get_rag_context_for_diagnosis(prediction_class_name, symptoms_text)
        )

        analysis_prompt = build_analysis_prompt(
            prediction_class_name,
            confidence,
            context_source,
            medical_info,
            rag_sources,
            primary_info,
        )

        messages["messages"].append({"role": "system", "content": analysis_prompt})

        # Stream empathetic final analysis message
        final_res = await chat_client.chat.completions.create(
            model=chat_model,
            messages=messages["messages"],
            temperature=0.7,
            stream=True,
        )

        final_response = ""
        async for chunk in final_res:
            if chunk.choices[0].delta.content is not None:
                final_response += chunk.choices[0].delta.content
            # Check if streaming is complete
            if chunk.choices[0].finish_reason is not None:
                break

        # Buffered, not streamed live: the model sometimes invents a bracket citation (e.g. "[Source: CDC]") even with real sources given, so the full reply is checked before anything reaches the user - real sources are listed deterministically below regardless.
        # Upgrade: flush per sentence instead of the whole reply if that ever matters.
        final_response = re.sub(r"\[Source:[^\]]*\]", "", final_response).strip()
        await send_delta(final_response)

        # Add source information if available from RAG - one entry
        # per filename, not per chunk (several chunks often share a source).
        if rag_sources and len(rag_sources) > 0:
            filenames = []
            for source in rag_sources:
                filename = source.get(
                    "source", source.get("filename", "Medical Literature")
                )
                if filename not in filenames:
                    filenames.append(filename)
            sources_text = "\n\n**Sources:**\n" + "\n".join(
                f"{i}. {name}" for i, name in enumerate(filenames[:3], 1)
            )
            await send_delta(sources_text)
            final_response += sources_text

        await _send(websocket, Done())

        # Save AI reply with sources
        await save_message(
            current_session_id, user_id, "assistant", final_response
        )
        messages["messages"].append({"role": "assistant", "content": final_response})
    else:
        # Regular response (not analysis) - append to messages only (message already saved above if no analysis was triggered)
        messages["messages"].append({"role": "assistant", "content": ai_response})

    # Safely update message count
    if current_session_id in active_connections:
        active_connections[current_session_id]["message_count"] += 1


async def _reply(websocket: WebSocket, user_input: str, session_id: str, user_id: str, messages: dict, *args):
    """Runs one reply as its own task, so the receive loop can still hear a Stop while it streams."""
    sent: list[str] = []
    try:
        await _process_user_message(websocket, sent, user_input, session_id, user_id, messages, *args)
    except asyncio.CancelledError:
        # Stop pressed (or the browser left): keep what the user already saw, marked as cut short.
        partial = "".join(sent).strip()
        try:
            if partial:
                partial += "\n\n_(stopped)_"
                messages["messages"].append({"role": "assistant", "content": partial})
                await save_message(session_id, user_id, "assistant", partial)
            await _send(websocket, Done(stopped=True))
        except Exception:
            pass  # the socket is already gone
    except WebSocketDisconnect:
        pass
    except Exception:
        # Anything _process_user_message didn't handle itself (e.g. the analysis path).
        # One safe reply, and the socket stays open for the next message.
        logger.exception("Chat message failed")
        await _send_notice(websocket, SORRY)


async def _authenticate(websocket: WebSocket) -> Optional[dict]:
    """The first frame must be {"type": "auth", "token": ...}. Returns the user, or None after closing the socket."""
    try:
        raw = await asyncio.wait_for(websocket.receive_text(), AUTH_TIMEOUT_S)
        frame = client_frame.validate_json(raw)
    except WebSocketDisconnect:
        return None
    except (asyncio.TimeoutError, ValidationError):
        frame = None

    user = await verify_user_token(frame.token) if isinstance(frame, Auth) else None
    if not user:
        await websocket.close(code=4001, reason="Unauthorized")
        return None
    if not user["email_verified"]:
        # Every chat message spends OpenAI money, so it needs a real inbox behind the account.
        await websocket.close(code=4003, reason="Email not verified")
        return None
    return user


@router.websocket("/chat")
async def health_chat(websocket: WebSocket, session_id: str = Query(None)):
    """
    Real-time chat with persistent storage. Frames are defined in api/frames.py.
    1. Accept, then wait for the auth frame (token never goes in the URL)
    2. Load or create the chat session (?session_id= resumes one) and send its id
    3. Each message frame runs as a task that streams delta frames and ends with done;
       a stop frame cancels it, a message while one is running gets error "busy"
    """

    # Get model components from app state
    model = websocket.app.state.model
    label_encoder = websocket.app.state.label_encoder

    await websocket.accept()
    user = await _authenticate(websocket)
    if not user:
        return
    user_id = user["id"]

    # Decided once per connection, not per message - a user's key/model choice doesn't change mid-conversation.
    user_openai_key, user_openai_model = await get_user_openai_settings(user_id)
    if user_openai_key:
        chat_client = async_client(user_openai_key)
        # Guards against a stale/invalid stored value (e.g. the allowed list changed after this was saved) rather than trusting the DB blindly.
        chat_model = (
            user_openai_model
            if user_openai_model in ALLOWED_CUSTOM_MODELS
            else DEFAULT_CUSTOM_MODEL
        )
    else:
        chat_client = openai_client
        chat_model = DEFAULT_MODEL

    try:
        # Use the session_id from query parameter if provided, otherwise create new
        session = await get_or_create_session(user_id, session_id)
        current_session_id = session["id"]
        chat_history = await load_chat_history(user_id, current_session_id)

        # The client has no way to know a brand-new session's id otherwise - without this, refreshing a "new chat" spawns a second, orphaned session.
        await _send(websocket, Session(id=current_session_id))
    except Exception:
        logger.exception("Could not load chat session")
        await _send_notice(websocket, "Could not load this chat. Please refresh and try again.")
        await websocket.close()
        return

    # Get user profile for personalized interactions
    user_profile = None
    try:
        user_profile = await get_profile(user_id)
    except Exception as e:
        logger.warning(f"Warning: Could not load user profile: {e}")

    full_prompt = build_system_prompt(user_profile)

    # Initialize conversation memory
    messages = {
        "messages": [
            {
                "role": "system",
                "content": full_prompt,
            }
        ],
    }

    for msg in chat_history:
        # chat_history entries come from DB; append into the messages list
        messages["messages"].append(
            {
                "role": msg["role"],
                "content": msg["content"],
            }
        )

    active_connections[current_session_id] = {
        "websocket": websocket,
        "user_id": user_id,
        "messages": messages,
        "message_count": len(chat_history),
    }

    reply_task: Optional[asyncio.Task] = None
    try:
        while True:
            try:
                frame = client_frame.validate_json(await websocket.receive_text())
            except ValidationError:
                await _send(websocket, Error(code="bad_frame", message="Unrecognized message."))
                continue

            if isinstance(frame, Stop):
                if reply_task and not reply_task.done():
                    reply_task.cancel()
                continue
            if not isinstance(frame, Message):  # a second auth frame
                await _send(websocket, Error(code="bad_frame", message="Already signed in."))
                continue
            if reply_task and not reply_task.done():
                await _send(websocket, Error(code="busy", message="Still answering. Press Stop or wait for the reply."))
                continue

            user_input = frame.text
            if len(user_input) > MAX_MESSAGE_LENGTH:
                await _send_notice(
                    websocket,
                    f"Message too long ({len(user_input)} characters). Please keep it under {MAX_MESSAGE_LENGTH} characters.",
                )
                continue

            if not limiter.limiter.hit(CHAT_RATE_LIMIT, user_id):
                await _send_notice(
                    websocket, "You are sending messages too fast. Please wait a moment."
                )
                continue

            # Users with their own OpenAI key pay for their messages, so only the app's key is capped.
            if not user_openai_key and not await use_daily_message(user_id, settings.daily_message_limit):
                await _send_notice(websocket, DAILY_LIMIT_NOTICE)
                continue

            reply_task = asyncio.create_task(
                _reply(
                    websocket,
                    user_input,
                    current_session_id,
                    user_id,
                    messages,
                    model,
                    label_encoder,
                    chat_client,
                    chat_model,
                )
            )

    except WebSocketDisconnect:
        pass  # normal: the user closed the tab or lost connection
    finally:
        # Runs on every exit, including crashes, so a dead chat is never left in memory or still calling OpenAI.
        if reply_task and not reply_task.done():
            reply_task.cancel()
        active_connections.pop(current_session_id, None)
