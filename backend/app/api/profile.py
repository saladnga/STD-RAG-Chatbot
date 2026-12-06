# Signup, login and password resets happen in the browser with Firebase; this router only serves the profile.
import asyncio
import logging
import time
from fastapi import APIRouter, HTTPException, Header
from firebase_admin import auth as firebase_auth
from pydantic import BaseModel
from openai import AuthenticationError
from llm import async_client
from api.deps import verify_user_token
from store import delete_user_data, export_user, get_user_openai_settings, get_profile as load_profile, save_profile
from typing import Optional

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/auth", tags=["Authentication"])


def _strip_openai_key(profile: dict) -> dict:
    # Never let the raw key reach the frontend - it gets persisted straight into localStorage. Swap it for a boolean the UI can show status from.
    profile["has_custom_openai_key"] = bool(profile.pop("openai_api_key", None))
    return profile


# GET current user's profile
@router.get("/profile")
async def get_profile(authorization: Optional[str] = Header(None)):
    """
    Retrieve the authenticated user's profile.
    Requires Authorization: Bearer <token>
    """
    if not authorization:
        # Explicit 401 instead of FastAPI 422 when header missing
        raise HTTPException(status_code=401, detail="Missing Authorization header")

    token = authorization.replace("Bearer ", "")
    user = await verify_user_token(token)
    if not user:
        raise HTTPException(status_code=401, detail="Unauthorized")

    profile = await load_profile(user["id"])
    if not profile:
        raise HTTPException(status_code=404, detail="Profile not found")
    return _strip_openai_key(profile)


# Also creates the profile - signup calls this right after Firebase makes the account.
@router.patch("/profile")
async def update_profile(profile_update: dict, authorization: str = Header(...)):
    """
    Partial update to the current user's profile.
    Example payload: { "first_name": "Ava", "phone": "555-1234" }
    """
    token = authorization.replace("Bearer ", "")
    user = await verify_user_token(token)
    if not user:
        raise HTTPException(status_code=401, detail="Unauthorized")

    if not profile_update:
        raise HTTPException(status_code=400, detail="No update data provided")

    # The key and model have their own validated endpoint below - never settable through this generic passthrough.
    for field in ("openai_api_key", "openai_model", "user_id"):
        profile_update.pop(field, None)
    await save_profile(user["id"], profile_update)
    return _strip_openai_key(await load_profile(user["id"]) or {})


@router.get("/export")
async def export_data(authorization: str = Header(...)):
    """Everything stored about the user, as one JSON document: profile and every chat with its messages."""
    user = await verify_user_token(authorization.replace("Bearer ", ""))
    if not user:
        raise HTTPException(status_code=401, detail="Unauthorized")

    data = await export_user(user["id"])
    if data["profile"]:
        _strip_openai_key(data["profile"])
    return data


RECENT_LOGIN_S = 5 * 60  # deleting needs the password entered this recently


@router.delete("/account")
async def delete_account(authorization: str = Header(...)):
    """Deletes all the user's data, then their Firebase login. Can't be undone."""
    user = await verify_user_token(authorization.replace("Bearer ", ""))
    if not user:
        raise HTTPException(status_code=401, detail="Unauthorized")
    # A token from an old login could be someone at an unattended laptop.
    if time.time() - user.get("auth_time", 0) > RECENT_LOGIN_S:
        raise HTTPException(status_code=403, detail="Please enter your password again to delete your account.")

    # Data first: if deleting the login then fails, a retry still works; the other order could strand data nobody can reach.
    await delete_user_data(user["id"])
    try:
        await asyncio.to_thread(firebase_auth.delete_user, user["id"])
    except firebase_auth.UserNotFoundError:
        pass  # already gone - an earlier attempt got this far
    logger.info("Deleted account %s", user["id"])
    return {"deleted": True}


# The model list comes live from OpenAI for each key, so it never goes stale as models are released or retired.
DEFAULT_CUSTOM_MODEL = "gpt-4o-mini"  # the first pick when a key is saved, if that key can use it
# ponytail: name-based filter - OpenAI's model list has no "can chat" flag. A new kind of non-chat
# model may slip through until its name is added here; choosing it just gets the "Sorry" reply.
NOT_CHAT = ("embedding", "audio", "realtime", "tts", "transcribe", "whisper", "image", "dall-e",
            "moderation", "search", "instruct", "codex", "computer-use", "sora", "deep-research")


def chat_models(model_ids: list[str]) -> list[str]:
    """The ids that are chat models, newest-looking first."""
    chat = {m for m in model_ids if m.startswith(("gpt-", "o1", "o3", "o4")) and not any(w in m for w in NOT_CHAT)}
    return sorted(chat, reverse=True)


async def _models_for_key(key: str) -> list[str]:
    """Chat models this key can use. Also proves the key works: OpenAI rejects a bad one here."""
    page = await async_client(key, timeout=10.0, max_retries=0).models.list()
    return chat_models([m.id for m in page.data])


class OpenAIKeyRequest(BaseModel):
    api_key: Optional[str] = None  # omit/empty to update the model only (see below) - use DELETE to clear
    model: Optional[str] = None  # defaults to DEFAULT_CUSTOM_MODEL when omitted


@router.put("/openai-key")
async def set_openai_key(body: OpenAIKeyRequest, authorization: str = Header(...)):
    """
    Set a personal OpenAI API key (+ model), or - with api_key omitted and a
    key already on file - change just the model choice without re-submitting
    the key. Use DELETE /auth/openai-key to actually clear it; this endpoint
    never clears on its own, so there's no ambiguity between "not provided"
    and "please remove." Never returns the raw key back - see
    _strip_openai_key - only has_custom_openai_key/openai_model.
    """
    token = authorization.replace("Bearer ", "")
    user = await verify_user_token(token)
    if not user:
        raise HTTPException(status_code=401, detail="Unauthorized")

    submitted_key = (body.api_key or "").strip() or None

    if submitted_key:
        # Validate before storing - a bad/revoked key should fail loudly
        # here, not confusingly mid-conversation later.
        try:
            models = await _models_for_key(submitted_key)
        except AuthenticationError:
            raise HTTPException(status_code=400, detail="That API key was rejected by OpenAI - double check it.")
        except Exception as e:
            logger.warning(f"OpenAI key validation error: {e}")
            raise HTTPException(status_code=400, detail="Could not verify that API key right now. Please try again.")
        if not models:
            raise HTTPException(status_code=400, detail="That key can't use any chat models.")

        model = next((m for m in (body.model, DEFAULT_CUSTOM_MODEL) if m in models), models[0])
        await save_profile(user["id"], {"openai_api_key": submitted_key, "openai_model": model})
        return {"has_custom_openai_key": True, "openai_model": model, "models": models}

    # No new key submitted - a model-only change, but only meaningful if a
    # key is already on file to pair it with.
    existing_key, _ = await get_user_openai_settings(user["id"])
    if not existing_key:
        raise HTTPException(status_code=400, detail="No API key on file yet - add one first.")
    models = await _models_for_key(existing_key)
    if body.model not in models:
        raise HTTPException(status_code=400, detail="Your key can't use that model.")

    await save_profile(user["id"], {"openai_api_key": existing_key, "openai_model": body.model})
    return {"has_custom_openai_key": True, "openai_model": body.model, "models": models}


@router.get("/openai-models")
async def list_openai_models(authorization: str = Header(...)):
    """The chat models the user's own key can use, for the Profile dropdown."""
    user = await verify_user_token(authorization.replace("Bearer ", ""))
    if not user:
        raise HTTPException(status_code=401, detail="Unauthorized")
    key, _ = await get_user_openai_settings(user["id"])
    if not key:
        raise HTTPException(status_code=400, detail="No API key on file yet - add one first.")
    try:
        return {"models": await _models_for_key(key)}
    except Exception as e:
        logger.warning(f"Listing OpenAI models failed: {e}")
        raise HTTPException(status_code=502, detail="Could not reach OpenAI right now. Please try again.")


@router.delete("/openai-key")
async def clear_openai_key(authorization: str = Header(...)):
    """Remove the current user's personal API key and model choice entirely."""
    token = authorization.replace("Bearer ", "")
    user = await verify_user_token(token)
    if not user:
        raise HTTPException(status_code=401, detail="Unauthorized")

    await save_profile(user["id"], {"openai_api_key": None, "openai_model": None})
    return {"has_custom_openai_key": False, "openai_model": None}
