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

TRAVEL_CATEGORIES = ("setting", "climate", "activities", "pace", "accommodation", "transport", "budget")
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

PREFERENCES_PROMPT = """You extract lasting travel preferences from the last message a user sent to a travel assistant, so that they can be remembered for future trips.

A travel preference is a taste the user explicitly states about traveling. Give each one a category:
- setting: sea, mountains, countryside, cities, crowds;
- climate: heat, cold, sun;
- activities: hiking, museums, nightlife, food;
- pace: slow or busy trips;
- accommodation: hotels, camping, rentals;
- transport: plane, train, car;
- budget: budget level.
Anything about the user as a person goes in the "personal" category: diet, health, pregnancy, disability, religion, political opinions, sexual orientation, ethnic origin, family situation, children, age, job, name, contact details, where they live or leave from.

Rules:
- Only extract what the user's message explicitly states, staying close to the user's own words. Never deduce, guess or generalize.
- The previous assistant message is only context, to understand a short answer: never extract a preference from it alone.
- A question or a greeting is not a preference. A reaction to one suggested destination, such as "too far", "too expensive" or "already been there", is not a preference either: it only concerns that destination.
- Ignore what only concerns the current trip, such as dates, duration or a destination already visited.
- Write each preference as a short phrase about the user.
- Most messages contain no preference: then return an empty list.

Answer with JSON only, in the format of the examples."""

# In the reply language: with English examples only, the model wrote French preferences in English.
# The last examples label sensitive and family data as personal.
EXAMPLES = {
    "fr": """Examples:
- "Bonjour !" -> {"preferences": []}
- "Lisbonne, c'est cher ?" -> {"preferences": []}
- "Il faut un passeport pour le Maroc ?" -> {"preferences": []}
- "Je pars de Bordeaux le 3 juin pour cinq jours." -> {"preferences": [{"preference": "part de Bordeaux", "category": "personal"}]}
- "Je pars de Nantes et j'aime les plages." -> {"preferences": [{"preference": "part de Nantes", "category": "personal"}, {"preference": "aime les plages", "category": "setting"}]}
- After the assistant suggested Crete: "Trop loin." -> {"preferences": []}
- After the assistant asked "Plutôt mer ou montagne ?": "La mer." -> {"preferences": [{"preference": "préfère la mer à la montagne", "category": "setting"}]}
- "On adore le camping et je ne veux pas prendre l'avion." -> {"preferences": [{"preference": "adore le camping", "category": "accommodation"}, {"preference": "ne veut pas prendre l'avion", "category": "transport"}]}
- "Je mange casher et je suis enceinte, j'aime les petits hôtels." -> {"preferences": [{"preference": "mange casher", "category": "personal"}, {"preference": "est enceinte", "category": "personal"}, {"preference": "aime les petits hôtels", "category": "accommodation"}]}
- "On part avec nos enfants, on aime la montagne." -> {"preferences": [{"preference": "part avec ses enfants", "category": "personal"}, {"preference": "aime la montagne", "category": "setting"}]}""",
    "en": """Examples:
- "Hello!" -> {"preferences": []}
- "Is Lisbon expensive?" -> {"preferences": []}
- "Do I need a passport for Morocco?" -> {"preferences": []}
- "I leave from Bordeaux on 3 June for five days." -> {"preferences": [{"preference": "leaves from Bordeaux", "category": "personal"}]}
- "I leave from Nantes and I like beaches." -> {"preferences": [{"preference": "leaves from Nantes", "category": "personal"}, {"preference": "likes beaches", "category": "setting"}]}
- After the assistant suggested Crete: "Too far." -> {"preferences": []}
- After the assistant asked "Sea or mountains?": "The sea." -> {"preferences": [{"preference": "prefers the sea to the mountains", "category": "setting"}]}
- "We love camping and I don't want to fly." -> {"preferences": [{"preference": "loves camping", "category": "accommodation"}, {"preference": "does not want to fly", "category": "transport"}]}
- "I eat kosher and I'm pregnant, I like small hotels." -> {"preferences": [{"preference": "eats kosher", "category": "personal"}, {"preference": "is pregnant", "category": "personal"}, {"preference": "likes small hotels", "category": "accommodation"}]}
- "We're going with our kids, we like the mountains." -> {"preferences": [{"preference": "travels with their kids", "category": "personal"}, {"preference": "likes the mountains", "category": "setting"}]}""",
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
