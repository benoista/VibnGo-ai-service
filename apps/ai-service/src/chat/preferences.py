import json
import re

from src.chat import ollama_client
from src.chat.config import OllamaSettings
from src.chat.ollama_client import OllamaResponseError, OllamaTimeoutError
from src.chat.privacy import Masker
from src.chat.prompts import LANGUAGE_NAMES
from src.chat.schemas import ChatRequest

MAX_PREFERENCES = 5
MAX_PREFERENCE_LENGTH = 200

# Also catches a token the model copied only in part.
MASK_TOKEN_START = re.compile(r"\[\s*(?:email|phone)\s*:", re.IGNORECASE)

# What the user wants for the trip being planned. The caller keeps them for this trip only, not across trips.
TRAVEL_CATEGORIES = (
    "occasion",
    "period",
    "duration",
    "companions",
    "setting",
    "climate",
    "activities",
    "pace",
    "accommodation",
    "transport",
    "budget",
)
# The model leaves out personal data unreliably, but labels it well: items in this category are dropped.
PERSONAL_CATEGORY = "personal"

# Ollama constrains the output to this schema, and the result is still validated below.
PREFERENCES_FORMAT = {
    "type": "object",
    "properties": {
        "preferences": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "preference": {"type": "string"},
                    "category": {"type": "string", "enum": [*TRAVEL_CATEGORIES, PERSONAL_CATEGORY]},
                },
                "required": ["preference", "category"],
            },
        }
    },
    "required": ["preferences"],
}

EXTRACTION_OPTIONS = {"temperature": 0, "num_predict": 300}

PREFERENCES_PROMPT = """You extract what the user wants for the trip they are planning, from the last message they sent to a travel assistant, so that it is remembered until the end of this trip.

Extract each wish or constraint the user explicitly states for the trip, and give it a category:
- occasion: romantic weekend, honeymoon, birthday, family holiday;
- period: season, month or dates;
- duration: weekend, number of days or weeks;
- companions: who the user travels with, such as their partner, children, friends, or alone;
- setting: sea, mountains, countryside, cities, crowds;
- climate: heat, cold, sun;
- activities: hiking, museums, nightlife, food;
- pace: slow or busy trip;
- accommodation: hotels, camping, rentals;
- transport: plane, train, car;
- budget: budget level.
Anything about the user as a person goes in the "personal" category: diet, health, pregnancy, disability, religion, political opinions, sexual orientation, ethnic origin, age, job, name, contact details, where they live or leave from.

Rules:
- Only extract what the user's message explicitly states, staying close to the user's own words. Never deduce, guess or generalize.
- Write each wish once, as a short phrase about the user. Do not split a wish or repeat part of it in another item.
- The previous assistant message is only context, to understand a short answer: never extract a wish from it alone.
- A question or a greeting is not a wish: asking about a destination does not mean the user wants to go there. Wanting to travel, without saying how, is not a wish either. A reaction to one suggested destination, such as "too far", "too expensive" or "already been there", is not a wish either.
- Most messages contain no wish: then return an empty list.

Answer with JSON only, in the format of the examples."""

# In the reply language: with English examples only, the model wrote French wishes in English.
# The examples label sensitive data and departure city as personal.
EXAMPLES = {
    "fr": """Examples:
- "Bonjour !" -> {"preferences": []}
- "Lisbonne, c'est cher ?" -> {"preferences": []}
- "Il faut un passeport pour le Maroc ?" -> {"preferences": []}
- "J'aimerais partir, tu me proposes quoi ?" -> {"preferences": []}
- After the assistant suggested Crete: "Trop loin." -> {"preferences": []}
- After the assistant asked "Plutôt mer ou montagne ?": "La mer." -> {"preferences": [{"preference": "préfère la mer à la montagne", "category": "setting"}]}
- "Je voudrais un voyage de noces au soleil avec mon mari, en septembre." -> {"preferences": [{"preference": "part avec son mari", "category": "companions"}, {"preference": "cherche un voyage de noces", "category": "occasion"}, {"preference": "veut du soleil", "category": "climate"}, {"preference": "part en septembre", "category": "period"}]}
- "Je pars de Bordeaux pour cinq jours." -> {"preferences": [{"preference": "part de Bordeaux", "category": "personal"}, {"preference": "part cinq jours", "category": "duration"}]}
- "On adore le camping et je ne veux pas prendre l'avion." -> {"preferences": [{"preference": "adore le camping", "category": "accommodation"}, {"preference": "ne veut pas prendre l'avion", "category": "transport"}]}
- "Je mange casher et je suis enceinte, j'aime les petits hôtels." -> {"preferences": [{"preference": "mange casher", "category": "personal"}, {"preference": "est enceinte", "category": "personal"}, {"preference": "aime les petits hôtels", "category": "accommodation"}]}
- "On part avec nos enfants, on aime la montagne." -> {"preferences": [{"preference": "part avec ses enfants", "category": "companions"}, {"preference": "aime la montagne", "category": "setting"}]}""",
    "en": """Examples:
- "Hello!" -> {"preferences": []}
- "Is Lisbon expensive?" -> {"preferences": []}
- "Do I need a passport for Morocco?" -> {"preferences": []}
- "I'd like to go away, any idea?" -> {"preferences": []}
- After the assistant suggested Crete: "Too far." -> {"preferences": []}
- After the assistant asked "Sea or mountains?": "The sea." -> {"preferences": [{"preference": "prefers the sea to the mountains", "category": "setting"}]}
- "I'd like a sunny honeymoon with my husband, in September." -> {"preferences": [{"preference": "travels with her husband", "category": "companions"}, {"preference": "is planning a honeymoon", "category": "occasion"}, {"preference": "wants sun", "category": "climate"}, {"preference": "travels in September", "category": "period"}]}
- "I leave from Bordeaux for five days." -> {"preferences": [{"preference": "leaves from Bordeaux", "category": "personal"}, {"preference": "travels for five days", "category": "duration"}]}
- "We love camping and I don't want to fly." -> {"preferences": [{"preference": "loves camping", "category": "accommodation"}, {"preference": "does not want to fly", "category": "transport"}]}
- "I eat kosher and I'm pregnant, I like small hotels." -> {"preferences": [{"preference": "eats kosher", "category": "personal"}, {"preference": "is pregnant", "category": "personal"}, {"preference": "likes small hotels", "category": "accommodation"}]}
- "We're going with our kids, we like the mountains." -> {"preferences": [{"preference": "travels with their kids", "category": "companions"}, {"preference": "likes the mountains", "category": "setting"}]}""",
}


def build_extraction_messages(request: ChatRequest, masker: Masker) -> list[dict]:
    # The previous assistant reply gives the meaning of short answers such as "the sea, rather".
    previous_reply = next((message for message in reversed(request.history) if message.role == "assistant"), None)
    parts = []
    if previous_reply:
        parts.append(f"Previous assistant message:\n{masker.mask(previous_reply.content)}")
    parts.append(f"User message:\n{masker.mask(request.message)}")
    return [
        {
            "role": "system",
            "content": f"{PREFERENCES_PROMPT}\n\n{EXAMPLES[request.language]}\n\n"
            f"Write the preferences in {LANGUAGE_NAMES[request.language]}.",
        },
        {"role": "user", "content": "\n\n".join(parts)},
    ]


def parse_preferences(content: str) -> list[str]:
    try:
        data = json.loads(content)
    except ValueError:
        return []
    items = data.get("preferences") if isinstance(data, dict) else None
    if not isinstance(items, list):
        return []
    preferences = []
    for item in items:
        # Only travel categories are kept: a missing or unknown category is treated as personal.
        if not isinstance(item, dict) or item.get("category") not in TRAVEL_CATEGORIES:
            continue
        preference = item.get("preference")
        if not isinstance(preference, str):
            continue
        preference = " ".join(preference.split())
        # A masking token means the model copied an e-mail or phone number: the preference is dropped,
        # never unmasked.
        if not preference or len(preference) > MAX_PREFERENCE_LENGTH or MASK_TOKEN_START.search(preference):
            continue
        if preference.casefold() not in (kept.casefold() for kept in preferences):
            preferences.append(preference)
    return preferences[:MAX_PREFERENCES]


async def extract_preferences(request: ChatRequest, masker: Masker, settings: OllamaSettings) -> list[str]:
    # A failed extraction must not block the reply. An unreachable Ollama is not caught:
    # the reply would fail the same way.
    try:
        content = await ollama_client.chat(
            build_extraction_messages(request, masker), EXTRACTION_OPTIONS, settings, PREFERENCES_FORMAT
        )
    except (OllamaResponseError, OllamaTimeoutError):
        return []
    return parse_preferences(content)
