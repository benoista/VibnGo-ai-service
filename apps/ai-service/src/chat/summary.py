from dataclasses import dataclass

from src.chat import ollama_client
from src.chat.config import OllamaSettings
from src.chat.ollama_client import OllamaResponseError, OllamaTimeoutError
from src.chat.privacy import Masker
from src.chat.prompts import LANGUAGE_NAMES, MAX_CONTEXT_MESSAGES
from src.chat.schemas import ChatRequest, HistoryMessage, Language

# Past 10 exchanges, the oldest messages are summarized down to the last 5 exchanges. Keeping 10 would
# summarize 2 messages on every turn, each time with an extra model call.
KEPT_MESSAGES = 10

# Bounds the summarization prompt when a caller sends a long history without a summary:
# older messages are dropped, as they were before summaries existed.
MAX_SUMMARIZED_MESSAGES = 40

# num_predict keeps the summary well under MAX_SUMMARY_LENGTH, so the caller can send it back.
SUMMARY_OPTIONS = {"temperature": 0, "num_predict": 300}

SUMMARY_PROMPT = """You keep the notes of a conversation between a user and the VibnGo travel assistant. The assistant will continue the conversation with your notes only, without the earlier messages.

You receive the previous notes, if any, and the new messages. Write updated notes that replace the previous ones: everything in the previous notes that is still true must appear in yours.

Write exactly these three lines:
Wishes: the user's travel wishes and constraints, such as departure city, season or dates, duration, budget, companions, pace, setting and activities.
Suggestions: each destination the assistant suggested, and whether the user accepted or rejected it, with the reason. Keep the rejected ones from the previous notes, so that they are not suggested again.
Open questions: what the user asked that is not answered yet, or "none".

Rules:
- Only write what was actually said. Never add, guess or interpret.
- When the user changed their mind, keep only their latest wish.
- Leave out small talk, general advice already given, names, e-mail addresses, phone numbers and sensitive personal information such as health, religion or political opinions. Never mention that the user gave contact details.
- Be brief: 120 words at most."""

ROLE_LABELS = {"user": "User", "assistant": "Assistant"}


@dataclass(frozen=True)
class Summary:
    text: str
    summarized_messages: int


def count_messages_to_summarize(history: list[HistoryMessage]) -> int:
    return len(history) - KEPT_MESSAGES if len(history) > MAX_CONTEXT_MESSAGES else 0


def build_summary_messages(
    previous_summary: str | None, messages: list[HistoryMessage], language: Language, masker: Masker
) -> list[dict]:
    parts = []
    if previous_summary:
        parts.append(f"Previous notes:\n{masker.mask(previous_summary)}")
    transcript = "\n".join(f"{ROLE_LABELS[message.role]}: {masker.mask(message.content)}" for message in messages)
    parts.append(f"New messages:\n{transcript}")
    return [
        {"role": "system", "content": f"{SUMMARY_PROMPT}\n\nWrite the summary in {LANGUAGE_NAMES[language]}."},
        {"role": "user", "content": "\n\n".join(parts)},
    ]


async def summarize(request: ChatRequest, masker: Masker, settings: OllamaSettings) -> Summary | None:
    """Summarizes the oldest messages with the previous summary. The text keeps the masking tokens."""
    count = count_messages_to_summarize(request.history)
    if not count:
        return None
    messages = request.history[:count][-MAX_SUMMARIZED_MESSAGES:]
    # A failed summary must not block the reply, which then falls back to the last 10 exchanges.
    # An unreachable Ollama is not caught: the reply would fail the same way.
    try:
        content = await ollama_client.chat(
            build_summary_messages(request.summary, messages, request.language, masker), SUMMARY_OPTIONS, settings
        )
    except (OllamaResponseError, OllamaTimeoutError):
        return None
    return Summary(text=content, summarized_messages=count)
