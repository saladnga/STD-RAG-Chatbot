"""
Every message the chat WebSocket carries, as JSON with a "type" field.
frontend/src/lib/frames.ts mirrors these by hand; tests/test_frames.py fails if the two drift apart.

Browser -> server:  auth (must be first) · message · stop · retry
Server -> browser:  session · delta · assessment · done · notice · error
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


class Retry(BaseModel):
    type: Literal["retry"]  # drop the last question and its answer, then ask again
    text: str | None = None  # the edited question; None regenerates the same one


ClientFrame = Annotated[Union[Auth, Message, Stop, Retry], Field(discriminator="type")]
client_frame = TypeAdapter(ClientFrame)


# --- Server -> browser ---

class Session(BaseModel):
    type: Literal["session"] = "session"
    id: str  # so a page refresh resumes this chat


class Delta(BaseModel):
    type: Literal["delta"] = "delta"
    text: str  # the next piece of the assistant's reply


class Assessment(BaseModel):
    type: Literal["assessment"] = "assessment"
    condition: str  # the ML model's most likely condition
    confidence: float  # percent, 0-100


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


ServerFrame = Union[Session, Delta, Assessment, Done, Notice, Error]
