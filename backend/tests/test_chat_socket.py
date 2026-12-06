"""The chat WebSocket protocol (api/frames.py), with every database and network call replaced by a fake."""

import asyncio
import json
from types import SimpleNamespace

import httpx
import openai
import pytest
from fastapi.testclient import TestClient
from starlette.websockets import WebSocketDisconnect

import main
import api.ws as chat
from triage.extract import NO_SYMPTOMS_REPLY, SYMPTOMS

SORRY = chat.SORRY


def _chunk(text=None, finish=None, tool_args=None):
    calls = [SimpleNamespace(function=SimpleNamespace(arguments=tool_args))] if tool_args else None
    delta = SimpleNamespace(content=text, tool_calls=calls)
    return SimpleNamespace(choices=[SimpleNamespace(delta=delta, finish_reason=finish)])


class EchoLLM:
    """Stands in for OpenAI: streams back "echo: <last user message>" in two pieces."""

    def __init__(self):
        self.chat = SimpleNamespace(completions=SimpleNamespace(create=self.create))
        self.calls = []  # the kwargs of every request, to check which tools were offered

    async def create(self, messages, **kwargs):
        self.calls.append({"messages": messages, **kwargs})
        text = f"echo: {messages[-1]['content']}"

        async def stream():
            yield _chunk(text[:8])
            yield _chunk(text[8:])
            yield _chunk(finish="stop")

        return stream()


@pytest.fixture
def client(monkeypatch):
    async def fake_verify(token):
        if token == "unverified":
            return {"id": "user-2", "email": None, "email_verified": False}
        if token.startswith("good"):  # "good", "good-a", "good-b": one user per token
            return {"id": f"user-{token}", "email": "user@example.com", "email_verified": True}
        return None

    async def fake_settings(user_id):
        return None, None  # no personal OpenAI key

    async def fake_session(user_id, session_id):
        return {"id": f"session-{user_id}"}

    async def fake_history(user_id, session_id):
        return []

    async def do_nothing(*args, **kwargs):
        return None

    async def no_profile(user_id):
        return None

    async def within_budget(user_id, limit):
        return True

    async def no_rag(question):
        return "", []

    monkeypatch.setattr(chat, "verify_user_token", fake_verify)
    monkeypatch.setattr(chat, "get_user_openai_settings", fake_settings)
    monkeypatch.setattr(chat, "get_or_create_session", fake_session)
    monkeypatch.setattr(chat, "load_chat_history", fake_history)
    monkeypatch.setattr(chat, "save_message", do_nothing)
    monkeypatch.setattr(chat, "delete_last_exchange", do_nothing)
    monkeypatch.setattr(chat, "update_session_title", do_nothing)
    monkeypatch.setattr(chat, "get_profile", no_profile)
    monkeypatch.setattr(chat, "use_daily_message", within_budget)
    monkeypatch.setattr(chat, "get_rag_context_for_chat", no_rag)
    monkeypatch.setattr(chat, "openai_client", EchoLLM())
    monkeypatch.setattr(main.app.state, "model", None, raising=False)
    monkeypatch.setattr(main.app.state, "label_encoder", None, raising=False)
    return TestClient(main.app)


def _signed_in(client, token="good"):
    """Open the socket, send the auth frame, and read the session frame."""
    ws = client.websocket_connect("/ws/chat")
    conn = ws.__enter__()
    conn.send_json({"type": "auth", "token": token})
    assert conn.receive_json()["type"] == "session"
    return ws, conn


def _reply(conn, assessments=None):
    """Read frames until the reply ends; returns (text, last frame). Assessment frames go in `assessments`."""
    text = ""
    while True:
        frame = conn.receive_json()
        if frame["type"] == "delta":
            text += frame["text"]
        elif frame["type"] == "assessment":
            (assessments if assessments is not None else []).append(frame)
        else:
            return text, frame


def _closed_with(client, first_frame):
    with pytest.raises(WebSocketDisconnect) as closed:
        with client.websocket_connect("/ws/chat") as ws:
            if first_frame is not None:
                ws.send_json(first_frame)
            ws.receive_text()
    return closed.value.code


def test_reply_streams_as_deltas_then_done(client):
    ws, conn = _signed_in(client)
    conn.send_json({"type": "message", "text": "hello"})
    assert _reply(conn) == ("echo: hello", {"type": "done", "stopped": False})
    ws.__exit__(None, None, None)


def test_bad_token_closes_with_4001(client):
    assert _closed_with(client, {"type": "auth", "token": "bad"}) == 4001


def test_message_before_auth_closes_with_4001(client):
    assert _closed_with(client, {"type": "message", "text": "hi"}) == 4001


def test_unverified_email_closes_with_4003(client):
    assert _closed_with(client, {"type": "auth", "token": "unverified"}) == 4003


def test_garbage_frame_is_an_error_not_a_crash(client):
    ws, conn = _signed_in(client)
    conn.send_text("not json")
    assert conn.receive_json()["code"] == "bad_frame"
    conn.send_json({"type": "message", "text": "still here?"})
    assert _reply(conn)[0] == "echo: still here?"
    ws.__exit__(None, None, None)


def test_too_long_message_is_a_notice(client):
    ws, conn = _signed_in(client)
    conn.send_json({"type": "message", "text": "x" * 2001})
    frame = conn.receive_json()
    assert frame["type"] == "notice" and frame["text"].startswith("Message too long")
    ws.__exit__(None, None, None)


def test_rate_limited_message_is_a_notice(client, monkeypatch):
    monkeypatch.setattr(chat.limiter.limiter, "hit", lambda *args: False)
    ws, conn = _signed_in(client)
    conn.send_json({"type": "message", "text": "hello"})
    assert conn.receive_json()["text"].startswith("You are sending messages too fast")
    ws.__exit__(None, None, None)


async def _crash(*args, **kwargs):
    raise RuntimeError("postgres://admin:secret-password@db.internal")


def test_unexpected_error_sends_safe_notice_and_keeps_socket_open(client, monkeypatch):
    monkeypatch.setattr(chat, "get_rag_context_for_chat", _crash)
    ws, conn = _signed_in(client)
    for _ in range(2):  # the second round proves the socket survived the first crash
        conn.send_json({"type": "message", "text": "hello"})
        assert conn.receive_json() == {"type": "notice", "text": SORRY}
    ws.__exit__(None, None, None)


def test_history_load_failure_sends_safe_notice(client, monkeypatch):
    async def crash(user_id, session_id):
        raise RuntimeError("history table unreachable")

    monkeypatch.setattr(chat, "load_chat_history", crash)
    with client.websocket_connect("/ws/chat") as ws:
        ws.send_json({"type": "auth", "token": "good"})
        assert ws.receive_json()["text"] == "Could not load this chat. Please refresh and try again."


def test_daily_limit_stops_before_any_llm_call(client, monkeypatch):
    async def over_budget(user_id, limit):
        return False

    monkeypatch.setattr(chat, "use_daily_message", over_budget)
    monkeypatch.setattr(chat, "get_rag_context_for_chat", _crash)
    ws, conn = _signed_in(client)
    conn.send_json({"type": "message", "text": "hello"})
    assert conn.receive_json()["text"].startswith("You've reached today's limit")
    ws.__exit__(None, None, None)


def test_own_openai_key_skips_the_daily_limit(client, monkeypatch):
    async def own_key(user_id):
        return "sk-their-own", None

    async def budget_must_not_be_checked(user_id, limit):
        raise AssertionError("budget checked for a user with their own key")

    monkeypatch.setattr(chat, "get_user_openai_settings", own_key)
    monkeypatch.setattr(chat, "use_daily_message", budget_must_not_be_checked)
    monkeypatch.setattr(chat, "get_rag_context_for_chat", _crash)
    ws, conn = _signed_in(client)
    conn.send_json({"type": "message", "text": "hello"})
    assert conn.receive_json()["text"] == SORRY  # got past the budget to the (crashing) LLM step
    ws.__exit__(None, None, None)


async def _slow_rag(question):
    await asyncio.sleep(30)  # a reply still being worked on
    return "", []


def test_stop_cancels_the_running_reply(client, monkeypatch):
    monkeypatch.setattr(chat, "get_rag_context_for_chat", _slow_rag)
    ws, conn = _signed_in(client)
    conn.send_json({"type": "message", "text": "hello"})
    conn.send_json({"type": "stop"})
    assert conn.receive_json() == {"type": "done", "stopped": True}
    ws.__exit__(None, None, None)


def test_second_message_while_answering_is_busy(client, monkeypatch):
    monkeypatch.setattr(chat, "get_rag_context_for_chat", _slow_rag)
    ws, conn = _signed_in(client)
    conn.send_json({"type": "message", "text": "first"})
    conn.send_json({"type": "message", "text": "second"})
    assert conn.receive_json()["code"] == "busy"
    conn.send_json({"type": "stop"})
    assert conn.receive_json()["stopped"] is True
    ws.__exit__(None, None, None)


def test_two_users_chatting_at_once_get_their_own_replies(client):
    ws_a, a = _signed_in(client, "good-a")
    ws_b, b = _signed_in(client, "good-b")
    a.send_json({"type": "message", "text": "from A"})
    b.send_json({"type": "message", "text": "from B"})
    assert _reply(b)[0] == "echo: from B"
    assert _reply(a)[0] == "echo: from A"
    ws_a.__exit__(None, None, None)
    ws_b.__exit__(None, None, None)


def test_red_flag_message_opens_with_the_urgent_notice(client):
    ws, conn = _signed_in(client)
    conn.send_json({"type": "message", "text": "I suddenly have really bad pain in one testicle"})
    first = conn.receive_json()
    assert first["type"] == "delta" and "testicular torsion" in first["text"]
    text, end = _reply(conn)
    assert end["type"] == "done" and text.startswith("echo:")  # the model's reply follows the notice
    ws.__exit__(None, None, None)


def test_earlier_sources_footer_is_not_sent_back_to_the_model():
    history = [
        {"role": "user", "content": "how is chlamydia treated?"},
        {"role": "assistant", "content": "With antibiotics.\n\n**Sources:**\n1. guide.pdf, p. 3"},
    ]
    assert chat._for_model(history)[1]["content"] == "With antibiotics."
    assert history[1]["content"].endswith("p. 3")  # the saved reply is unchanged


class AssessingLLM(EchoLLM):
    """Calls assess_risk (in two argument pieces, as the API streams them) on the first
    request, then writes the assessment reply on the second."""

    async def create(self, messages, **kwargs):
        self.calls.append(kwargs)
        if not isinstance(kwargs.get("tools"), list):  # omitted: no tool offered
            return await super().create(messages, **kwargs)
        args = json.dumps({s: "yes" if s == "dysuria" else "unknown" for s in SYMPTOMS})

        async def stream():
            yield _chunk(tool_args=args[:20])
            yield _chunk(tool_args=args[20:])
            yield _chunk(finish="tool_calls")

        return stream()


def test_assess_risk_tool_call_runs_the_prediction(client, monkeypatch):
    llm = AssessingLLM()
    seen = {}

    async def predict(report, model, label_encoder, feature_columns):
        seen["report"] = report
        return "UTI", 91.0, {"UTI": 0.91}

    async def diagnosis_rag(condition, symptoms_text):
        return "", [], "Built-in Knowledge Base", {}

    monkeypatch.setattr(chat, "openai_client", llm)
    monkeypatch.setattr(chat, "run_ml_prediction", predict)
    monkeypatch.setattr(chat, "get_rag_context_for_diagnosis", diagnosis_rag)
    monkeypatch.setattr(main.app.state, "model", object(), raising=False)
    monkeypatch.setattr(main.app.state, "label_encoder", object(), raising=False)
    ws, conn = _signed_in(client)
    conn.send_json({"type": "message", "text": "it burns when I pee"})
    cards = []
    text, end = _reply(conn, cards)
    assert seen["report"]["dysuria"] == "yes" and seen["report"]["fever"] == "unknown"
    assert cards == [{"type": "assessment", "condition": "UTI", "confidence": 91.0}]
    assert end["type"] == "done" and text.startswith("echo:")  # the second, assessment reply
    ws.__exit__(None, None, None)


def test_emergency_is_never_sent_to_assessment(client, monkeypatch):
    llm = AssessingLLM()
    monkeypatch.setattr(chat, "openai_client", llm)
    ws, conn = _signed_in(client)
    conn.send_json({"type": "message", "text": "I suddenly have really bad pain in one testicle"})
    text, end = _reply(conn)
    assert "testicular torsion" in text and end["type"] == "done"
    assert not any(isinstance(kwargs.get("tools"), list) for kwargs in llm.calls)
    ws.__exit__(None, None, None)


def test_sources_footer_only_when_the_reply_cites_a_document(client, monkeypatch):
    # Retrieval always finds something, even for "hello"; the footer must follow the reply, not the retrieval.
    async def some_chunks(question):
        return "context", [{"source": "guide.pdf", "page": 3, "chunk_index": 1}]

    monkeypatch.setattr(chat, "get_rag_context_for_chat", some_chunks)
    ws, conn = _signed_in(client)
    conn.send_json({"type": "message", "text": "hello"})
    assert "Sources" not in _reply(conn)[0]
    conn.send_json({"type": "message", "text": "Antibiotics [Source: guide.pdf, Chunk: 1]"})
    assert "**Sources:**\n1. guide.pdf, p. 3" in _reply(conn)[0]
    ws.__exit__(None, None, None)


def test_retry_regenerates_and_edit_replaces_the_last_question(client, monkeypatch):
    llm = EchoLLM()
    monkeypatch.setattr(chat, "openai_client", llm)
    ws, conn = _signed_in(client)
    conn.send_json({"type": "message", "text": "hello"})
    _reply(conn)
    conn.send_json({"type": "retry"})
    assert _reply(conn)[0] == "echo: hello"
    conn.send_json({"type": "retry", "text": "bye"})
    assert _reply(conn)[0] == "echo: bye"
    # The model never sees the replaced question or the earlier answers.
    contents = [m["content"] for m in llm.calls[-1]["messages"] if m["role"] != "system"]
    assert contents == ["bye"]
    ws.__exit__(None, None, None)


def test_retry_with_nothing_to_retry_is_an_error(client):
    ws, conn = _signed_in(client)
    conn.send_json({"type": "retry"})
    assert conn.receive_json()["type"] == "error"
    ws.__exit__(None, None, None)


class NoSymptomsLLM(AssessingLLM):
    """Calls assess_risk with only "no symptoms at all" marked yes."""

    async def create(self, messages, **kwargs):
        if not isinstance(kwargs.get("tools"), list):
            return await super().create(messages, **kwargs)
        self.calls.append(kwargs)
        args = json.dumps({s: "yes" if s == "is_asymptomatic" else "unknown" for s in SYMPTOMS})

        async def stream():
            yield _chunk(tool_args=args)
            yield _chunk(finish="tool_calls")

        return stream()


def test_no_symptoms_gets_test_advice_and_no_risk_card(client, monkeypatch):
    async def must_not_predict(*args):
        raise AssertionError("the model must not run without symptoms")

    monkeypatch.setattr(chat, "openai_client", NoSymptomsLLM())
    monkeypatch.setattr(chat, "run_ml_prediction", must_not_predict)
    monkeypatch.setattr(main.app.state, "model", object(), raising=False)
    monkeypatch.setattr(main.app.state, "label_encoder", object(), raising=False)
    ws, conn = _signed_in(client)
    conn.send_json({"type": "message", "text": "My partner tested positive but I feel fine"})
    cards = []
    text, end = _reply(conn, cards)
    assert text == NO_SYMPTOMS_REPLY and end["type"] == "done" and cards == []
    ws.__exit__(None, None, None)


class FlakyLLM(EchoLLM):
    """OpenAI on a bad day: times out before answering, then drops mid-reply, then recovers."""

    def __init__(self):
        super().__init__()
        self.failures = ["timeout", "dropped"]

    async def create(self, messages, **kwargs):
        failure = self.failures.pop(0) if self.failures else None
        if failure == "timeout":
            raise openai.APITimeoutError(request=httpx.Request("POST", "https://api.openai.com"))
        if failure == "dropped":

            async def stream():
                yield _chunk("Chlamydia is")
                raise openai.APIConnectionError(request=httpx.Request("POST", "https://api.openai.com"))

            return stream()
        return await super().create(messages, **kwargs)


def test_openai_failures_end_cleanly_and_the_next_message_works(client, monkeypatch):
    saved = []

    async def record(session_id, user_id, role, content, **kwargs):
        saved.append((role, content))

    monkeypatch.setattr(chat, "openai_client", FlakyLLM())
    monkeypatch.setattr(chat, "save_message", record)
    ws, conn = _signed_in(client)

    # 1. Timeout before the first word: one apology, the reply ends.
    conn.send_json({"type": "message", "text": "hello"})
    assert conn.receive_json() == {"type": "notice", "text": SORRY}

    # 2. Connection drops mid-reply: the user saw the start, then the apology ends it.
    conn.send_json({"type": "message", "text": "what is chlamydia"})
    text, end = _reply(conn)
    assert text == "Chlamydia is" and end == {"type": "notice", "text": SORRY}

    # 3. Same socket, OpenAI is back: a normal reply.
    conn.send_json({"type": "message", "text": "still there?"})
    text, end = _reply(conn)
    assert text == "echo: still there?" and end["type"] == "done"

    # Only the finished answer is saved: no half replies, no apologies in the history.
    assert [c for r, c in saved if r == "assistant"] == ["echo: still there?"]
    ws.__exit__(None, None, None)
