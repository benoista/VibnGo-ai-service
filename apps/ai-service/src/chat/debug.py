import os

from src.chat.intents import CLASSIFICATION_PROMPT
from src.chat.preferences import PREFERENCES_PROMPT
from src.chat.summary import SUMMARY_PROMPT

# Never enable in production: the response then contains the conversation as sent to the model.
DEBUG_ENV = "CHAT_DEBUG"

CALL_KINDS = ((SUMMARY_PROMPT, "summary"), (CLASSIFICATION_PROMPT, "intent"), (PREFERENCES_PROMPT, "preferences"))


def debug_enabled() -> bool:
    return os.getenv(DEBUG_ENV, "").strip().lower() in ("1", "true", "yes")


def call_kind(call: dict) -> str:
    system = call["messages"][0]["content"] if call["messages"] else ""
    return next((kind for prompt, kind in CALL_KINDS if system.startswith(prompt)), "reply")


def build_debug(calls: list[dict]) -> dict:
    """The model calls of one request, in the order they started, with e-mails and phones masked as sent."""
    return {"calls": [{"kind": call_kind(call), **call} for call in calls]}
