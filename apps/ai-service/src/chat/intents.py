import json
from typing import get_args
from src.chat import ollama_client
from src.chat.config import OllamaSettings
from src.chat.ollama_client import OllamaResponseError, OllamaTimeoutError
from src.chat.privacy import Masker
from src.chat.schemas import ChatRequest, Intent

INTENTS = get_args(Intent)

# Ollama constrains the output to this schema, and the result is still validated below.
INTENT_FORMAT = {
    "type": "object",
    "properties": {"intent": {"type": "string", "enum": list(INTENTS)}},
    "required": ["intent"],
}

CLASSIFICATION_OPTIONS = {"temperature": 0, "num_predict": 32}

CLASSIFICATION_PROMPT = """You classify the last message a user sent to a travel assistant. Choose exactly one category:
- recommendation: the user wants an idea of destination, trip or activity, describes what they wish for, or gives information to get a suggestion (departure city, duration, budget, companions).
- practical_question: a concrete question about travel logistics, such as visas, documents, transport, safety, health, money, packing or local customs.
- feedback: the user reacts to a previous suggestion from the assistant: accepts, rejects, objects or asks for a change. Short replies such as "too far", "too expensive", "already been there" or "rather something else" are feedback when the assistant made a suggestion before.
- off_topic: the message is not about travel at all. A reaction to the assistant's previous message is never off_topic.
Examples:
- "A romantic trip in spring?" -> recommendation
- "How early should I arrive at the airport?" -> practical_question
- After the assistant suggested Venice: "Rather by the sea." -> feedback
- After the assistant suggested Iceland: "Je préfère la chaleur." -> feedback
- "Comment faire une pâte à crêpes ?" -> off_topic
- "How do I declare my income taxes?" -> off_topic

Messages can be in any language. Answer with JSON only, for example {"intent": "recommendation"}."""


def build_classification_messages(request: ChatRequest, masker: Masker) -> list[dict]:
    # The previous assistant reply is the context that makes a message feedback.
    previous_reply = next((message for message in reversed(request.history) if message.role == "assistant"), None)
    parts = []
    if previous_reply:
        parts.append(f"Previous assistant message:\n{masker.mask(previous_reply.content)}")
    parts.append(f"User message to classify:\n{masker.mask(request.message)}")
    return [
        {"role": "system", "content": CLASSIFICATION_PROMPT},
        {"role": "user", "content": "\n\n".join(parts)},
    ]


def parse_intent(content: str) -> Intent | None:
    try:
        data = json.loads(content)
    except ValueError:
        return None
    intent = data.get("intent") if isinstance(data, dict) else None
    return intent if intent in INTENTS else None


async def classify(request: ChatRequest, masker: Masker, settings: OllamaSettings) -> Intent | None:
    # A failed classification must not block the reply. An unreachable Ollama is not caught:
    # the reply would fail the same way.
    try:
        content = await ollama_client.chat(
            build_classification_messages(request, masker), CLASSIFICATION_OPTIONS, settings, INTENT_FORMAT
        )
    except (OllamaResponseError, OllamaTimeoutError):
        return None
    return parse_intent(content)
