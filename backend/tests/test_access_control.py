from fastapi.testclient import TestClient
from starlette.requests import Request

import main
from api.deps import client_ip

client = TestClient(main.app)


def test_rag_ask_requires_login():
    assert client.post("/rag/ask", json={"question": "hi"}).status_code == 401


def _request(headers):
    raw = [(k.lower().encode(), v.encode()) for k, v in headers.items()]
    return Request({"type": "http", "headers": raw, "client": ("10.0.0.1", 1234)})

def test_rate_limit_key_ignores_spoofed_ip():
    # The client typed "6.6.6.6"; the proxy appended the real IP "203.0.113.5".
    assert client_ip(_request({"X-Forwarded-For": "6.6.6.6, 203.0.113.5"})) == "203.0.113.5"


def test_rate_limit_key_without_proxy():
    assert client_ip(_request({})) == "10.0.0.1"

def test_feedback_requires_login():
    body = {"session_id": "s", "rating": "down", "question": "q", "answer": "a"}
    assert client.post("/ws/feedback", json=body).status_code == 401


def test_pdf_serves_only_the_source_documents():
    name = "SEXUALLY TRANSMITTED INFECTIONS - How to recognize and prevent them.pdf"
    ok = client.get(f"/rag/pdf/{name}")
    assert ok.status_code == 200 and ok.headers["content-type"] == "application/pdf"
    # A colon is stripped from stored names; the chip's name still finds the file on disk.
    assert client.get("/rag/pdf/STI 101 An Overview of  Sexually Transmitted Infections.pdf").status_code == 200
    for bad in ["..%2Fconfig.py", "../../main.py", "nope.pdf"]:
        assert client.get(f"/rag/pdf/{bad}").status_code == 404


def test_own_key_dropdown_lists_only_chat_models():
    from api.profile import chat_models

    ids = ["gpt-4o-mini", "gpt-5.5", "o3", "text-embedding-3-small", "gpt-4o-mini-tts",
           "gpt-realtime", "whisper-1", "dall-e-3", "gpt-image-1", "omni-moderation-latest", "babbage-002"]
    assert chat_models(ids) == ["o3", "gpt-5.5", "gpt-4o-mini"]
