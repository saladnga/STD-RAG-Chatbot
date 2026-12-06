"""
Every message the chat WebSocket carries, as JSON with a "type" field.
frontend/src/lib/frames.ts mirrors these by hand; tests/test_frames.py fails if the two drift apart.

Browser -> server:  auth (must be first) · message · stop
Server -> browser:  session · delta · done · notice · error
"""

from typing import Annotated, Literal, Union

from pydantic import BaseModel, Field, TypeAdapter


# --- Browser -> server ---

class Auth(BaseModel):
    type: Literal["auth"]
    token: str  # Firebase ID token; sent as a message, not in the URL, so it never lands in proxy logs


class Message(BaseModel):
    type: Literal["message"]
    text: str


class Stop(BaseModel):
    type: Literal["stop"]  # cancel the reply that is streaming now


ClientFrame = Annotated[Union[Auth, Message, Stop], Field(discriminator="type")]
client_frame = TypeAdapter(ClientFrame)


# --- Server -> browser ---

class Session(BaseModel):
    type: Literal["session"] = "session"
    id: str  # so a page refresh resumes this chat


class Delta(BaseModel):
    type: Literal["delta"] = "delta"
    text: str  # the next piece of the assistant's reply


class Done(BaseModel):
    type: Literal["done"] = "done"
    stopped: bool = False  # true when the user pressed Stop


class Notice(BaseModel):
    type: Literal["notice"] = "notice"
    text: str  # a complete short reply on its own (rate limit, daily limit, something went wrong)


class Error(BaseModel):
    type: Literal["error"] = "error"
    code: Literal["busy", "bad_frame"]
    message: str


ServerFrame = Union[Session, Delta, Done, Notice, Error]
