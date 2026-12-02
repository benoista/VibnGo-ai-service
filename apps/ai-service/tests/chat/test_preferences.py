import json
import logging
import httpx
import pytest
from src.chat.preferences import (
    EXAMPLES,
    EXTRACTION_OPTIONS,
    MAX_PREFERENCE_LENGTH,
    MAX_PREFERENCES,
    PREFERENCES_FORMAT,
    PREFERENCES_PROMPT,
    TRAVEL_CATEGORIES,
    parse_preferences,
)

EMAIL = "jean.dupont@gmail.com"
PHONE = "06 12 34 56 78"
TOKEN = "[email:0b4e8a52-5c1e-4f7e-9a51-3f1f6d2b7c10]"


def preferences(*items, category="setting") -> str:
    return json.dumps({"preferences": [{"preference": item, "category": category} for item in items]})


def test_parse_preferences_accepts_valid_output():
    assert parse_preferences(preferences("préfère la mer à la montagne", "ne veut pas prendre l'avion")) == [
        "préfère la mer à la montagne",
        "ne veut pas prendre l'avion",
    ]


def test_parse_preferences_accepts_no_preference():
    assert parse_preferences(preferences()) == []


@pytest.mark.parametrize(
    "content",
    [
        "",
        "pas du json",
        "[]",
        '["aime la mer"]',
        "{}",
        '{"preferences": null}',
        '{"preferences": "aime la mer"}',
        '{"preferences": ["aime la mer"]}',
    ],
)
def test_parse_preferences_rejects_invalid_output(content):
    assert parse_preferences(content) == []


def test_parse_preferences_drops_invalid_items():
    items = [1, None, "aime la mer", ["aime la mer"], {"category": "setting"}]
    items += [{"preference": value, "category": "setting"} for value in (1, None, "", "   ", ["aime la mer"])]
    items += [{"preference": "a" * (MAX_PREFERENCE_LENGTH + 1), "category": "setting"}]
    items += [{"preference": "aime la randonnée", "category": "activities"}]
    content = json.dumps({"preferences": items})

    assert parse_preferences(content) == ["aime la randonnée"]


def test_parse_preferences_normalizes_whitespace_and_removes_duplicates():
    content = preferences("  aime   la mer ", "Aime la mer", "aime\nla randonnée")

    assert parse_preferences(content) == ["aime la mer", "aime la randonnée"]


@pytest.mark.parametrize("item", [f"écrire à {TOKEN}", "appeler le [phone:0b4e8a52", "[ Email : abc]"])
def test_parse_preferences_drops_items_with_masking_tokens(item):
    assert parse_preferences(preferences(item, "aime la mer")) == ["aime la mer"]


@pytest.mark.parametrize("category", TRAVEL_CATEGORIES)
def test_parse_preferences_keeps_travel_categories(category):
    assert parse_preferences(preferences("aime la mer", category=category)) == ["aime la mer"]


@pytest.mark.parametrize("category", ["personal", "health", "Setting", "", None])
def test_parse_preferences_drops_personal_and_unknown_categories(category):
    content = json.dumps(
        {
            "preferences": [
                {"preference": "mange halal", "category": category},
                {"preference": "aime la mer", "category": "setting"},
            ]
        }
    )

    assert parse_preferences(content) == ["aime la mer"]


def test_parse_preferences_drops_items_without_category():
    content = json.dumps({"preferences": [{"preference": "est diabétique"}]})

    assert parse_preferences(content) == []


def test_preferences_format_lists_every_category():
    category = PREFERENCES_FORMAT["properties"]["preferences"]["items"]["properties"]["category"]
    assert category["enum"] == [*TRAVEL_CATEGORIES, "personal"]


def test_parse_preferences_keeps_at_most_five():
    items = [f"préférence {index}" for index in range(MAX_PREFERENCES + 3)]

    assert parse_preferences(preferences(*items)) == items[:MAX_PREFERENCES]


def test_extraction_request_sent_to_ollama(client, fake_ollama):
    client.post("/chat", json={"message": "Je préfère la mer à la montagne."})

    [request] = fake_ollama.preference_requests
    assert request["url"].endswith("/api/chat")
    assert request["json"]["format"] == PREFERENCES_FORMAT
    assert request["json"]["options"] == EXTRACTION_OPTIONS
    assert request["json"]["messages"] == [
        {
            "role": "system",
            "content": f"{PREFERENCES_PROMPT}\n\n{EXAMPLES['fr']}\n\nWrite the preferences in French.",
        },
        {"role": "user", "content": "User message:\nJe préfère la mer à la montagne."},
    ]
    # The extraction is not mistaken for the classification.
    assert len(fake_ollama.classification_requests) == 1


def test_extraction_uses_requested_language(client, fake_ollama):
    client.post("/chat", json={"message": "I'd rather avoid flying.", "language": "en"})

    system = fake_ollama.preference_requests[0]["json"]["messages"][0]["content"]
    assert EXAMPLES["en"] in system
    assert EXAMPLES["fr"] not in system
    assert system.endswith("Write the preferences in English.")


def test_extraction_includes_last_assistant_reply_only(client, fake_ollama):
    history = [
        {"role": "user", "content": "J'aime le soleil."},
        {"role": "assistant", "content": "Plutôt mer ou montagne ?"},
    ]

    client.post("/chat", json={"message": "La mer.", "history": history})

    user_content = fake_ollama.preference_requests[0]["json"]["messages"][1]["content"]
    assert user_content == "Previous assistant message:\nPlutôt mer ou montagne ?\n\nUser message:\nLa mer."


def test_extraction_masks_personal_data(client, fake_ollama):
    history = [{"role": "assistant", "content": f"J'ai noté {EMAIL}."}]

    client.post("/chat", json={"message": f"Appelez-moi au {PHONE}, j'aime la mer. {EMAIL}", "history": history})

    payload = json.dumps(fake_ollama.preference_requests[0]["json"], ensure_ascii=False)
    assert EMAIL not in payload
    assert PHONE not in payload


def test_chat_returns_extracted_preferences(client, fake_ollama):
    fake_ollama.preference_content = preferences("préfère la mer à la montagne")

    response = client.post("/chat", json={"message": "Je préfère la mer à la montagne."})

    assert response.status_code == 200
    assert response.json()["extracted_preferences"] == ["préfère la mer à la montagne"]


def test_chat_returns_empty_list_without_preference(client, fake_ollama):
    response = client.post("/chat", json={"message": "Il faut un visa pour le Japon ?"})

    assert response.status_code == 200
    assert response.json()["extracted_preferences"] == []


def test_masked_data_copied_by_the_model_is_not_returned(client, fake_ollama):
    fake_ollama.preference_content = preferences(f"contact {TOKEN}", "aime la mer")

    response = client.post("/chat", json={"message": f"J'aime la mer, écrivez-moi à {EMAIL}"})

    assert response.json()["extracted_preferences"] == ["aime la mer"]


@pytest.mark.parametrize(
    "setup",
    [
        {"preference_content": "pas du json"},
        {"preference_status": 500},
        {"preference_status": 404},
        {"preference_error": httpx.ReadTimeout},
        {"preference_error": httpx.RemoteProtocolError},
    ],
)
def test_failed_extraction_still_replies_without_preferences(client, fake_ollama, setup):
    for name, value in setup.items():
        setattr(fake_ollama, name, value)

    response = client.post("/chat", json={"message": "Je préfère la mer."})

    assert response.status_code == 200
    assert response.json()["reply"] == "Bonjour"
    assert response.json()["intent"] == "recommendation"
    assert response.json()["extracted_preferences"] == []


def test_unreachable_ollama_during_extraction_returns_503(client, fake_ollama):
    fake_ollama.preference_error = httpx.ConnectError

    response = client.post("/chat", json={"message": "Je préfère la mer."})

    assert response.status_code == 503
    assert fake_ollama.requests == []


def test_preferences_are_not_logged(client, fake_ollama, caplog):
    caplog.set_level(logging.DEBUG)
    fake_ollama.preference_content = preferences("préfère la mer à la montagne")

    client.post("/chat", json={"message": "Je préfère la mer à la montagne."})

    logs = "\n".join(record.getMessage() for record in caplog.records)
    assert "mer" not in logs
