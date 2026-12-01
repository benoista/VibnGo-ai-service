import json
import logging
import httpx
import pytest
from src.chat.intents import (
    CLASSIFICATION_OPTIONS,
    CLASSIFICATION_PROMPT,
    INTENT_FORMAT,
    INTENTS,
    parse_intent,
)
from src.chat.prompts import OFF_TOPIC_INSTRUCTION

EMAIL = "jean.dupont@gmail.com"


@pytest.mark.parametrize("intent", INTENTS)
def test_parse_intent_accepts_each_intent(intent):
    assert parse_intent(json.dumps({"intent": intent})) == intent


@pytest.mark.parametrize(
    "content",
    [
        "",
        "recommendation",
        "pas du json",
        "[]",
        '"recommendation"',
        "{}",
        '{"intent": null}',
        '{"intent": 1}',
        '{"intent": "recommandation"}',
        '{"intent": "Recommendation"}',
        '{"intent": "booking"}',
    ],
)
def test_parse_intent_rejects_invalid_output(content):
    assert parse_intent(content) is None


def test_intent_format_lists_every_intent():
    assert INTENT_FORMAT["properties"]["intent"]["enum"] == list(INTENTS)
    assert set(INTENTS) == {"recommendation", "practical_question", "feedback", "off_topic"}


def test_classification_request_sent_to_ollama(client, fake_ollama):
    client.post("/chat", json={"message": "Il faut un visa pour le Japon ?"})

    [request] = fake_ollama.classification_requests
    assert request["url"].endswith("/api/chat")
    assert request["json"]["format"] == INTENT_FORMAT
    assert request["json"]["options"] == CLASSIFICATION_OPTIONS
    assert request["json"]["messages"] == [
        {"role": "system", "content": CLASSIFICATION_PROMPT},
        {"role": "user", "content": "User message to classify:\nIl faut un visa pour le Japon ?"},
    ]


def test_classification_includes_last_assistant_reply(client, fake_ollama):
    history = [
        {"role": "user", "content": "Je pars de Paris."},
        {"role": "assistant", "content": "Je vous propose Ljubljana."},
        {"role": "user", "content": "Pourquoi ?"},
    ]

    client.post("/chat", json={"message": "Trop loin.", "history": history})

    user_content = fake_ollama.classification_requests[0]["json"]["messages"][1]["content"]
    assert user_content == "Previous assistant message:\nJe vous propose Ljubljana.\n\nUser message to classify:\nTrop loin."


def test_classification_masks_personal_data(client, fake_ollama):
    history = [{"role": "assistant", "content": f"J'ai noté {EMAIL}."}]

    client.post("/chat", json={"message": f"Mon numéro est le 06 12 34 56 78 et {EMAIL}", "history": history})

    payload = json.dumps(fake_ollama.classification_requests[0]["json"], ensure_ascii=False)
    assert EMAIL not in payload
    assert "06 12 34 56 78" not in payload
    reply_payload = json.dumps(fake_ollama.requests[0]["json"], ensure_ascii=False)
    email_token = payload.split("[email:")[1].split("]")[0]
    assert f"[email:{email_token}]" in reply_payload


@pytest.mark.parametrize("intent", INTENTS)
def test_chat_returns_classified_intent(client, fake_ollama, intent):
    fake_ollama.classification_content = json.dumps({"intent": intent})

    response = client.post("/chat", json={"message": "Bonjour"})

    assert response.status_code == 200
    assert response.json()["intent"] == intent


def test_off_topic_adds_refocus_instruction(client, fake_ollama):
    fake_ollama.classification_content = '{"intent": "off_topic"}'

    client.post("/chat", json={"message": "Tu peux faire mes devoirs de maths ?"})

    system = fake_ollama.requests[0]["json"]["messages"][0]["content"]
    assert OFF_TOPIC_INSTRUCTION in system
    assert system.endswith(f"{OFF_TOPIC_INSTRUCTION}\n\nReply in French.")


@pytest.mark.parametrize("intent", ["recommendation", "practical_question", "feedback"])
def test_travel_intents_do_not_add_refocus_instruction(client, fake_ollama, intent):
    fake_ollama.classification_content = json.dumps({"intent": intent})

    client.post("/chat", json={"message": "Bonjour"})

    assert OFF_TOPIC_INSTRUCTION not in fake_ollama.requests[0]["json"]["messages"][0]["content"]


@pytest.mark.parametrize(
    "setup",
    [
        {"classification_content": "pas du json"},
        {"classification_content": '{"intent": "booking"}'},
        {"classification_status": 500},
        {"classification_error": httpx.ReadTimeout},
        {"classification_error": httpx.RemoteProtocolError},
    ],
)
def test_failed_classification_still_replies_without_intent(client, fake_ollama, caplog, setup):
    caplog.set_level(logging.INFO)
    for name, value in setup.items():
        setattr(fake_ollama, name, value)

    response = client.post("/chat", json={"message": "Une ville calme ?"})

    assert response.status_code == 200
    assert response.json()["reply"] == "Bonjour"
    assert response.json()["intent"] is None
    assert OFF_TOPIC_INSTRUCTION not in fake_ollama.requests[0]["json"]["messages"][0]["content"]
    assert any("intent=None" in record.getMessage() for record in caplog.records if record.name == "src.chat.router")


def test_unreachable_ollama_during_classification_returns_503(client, fake_ollama):
    fake_ollama.classification_error = httpx.ConnectError

    response = client.post("/chat", json={"message": "Une ville calme ?"})

    assert response.status_code == 503
    assert fake_ollama.requests == []


def test_intent_is_logged(client, fake_ollama, caplog):
    caplog.set_level(logging.INFO)
    fake_ollama.classification_content = '{"intent": "off_topic"}'

    client.post("/chat", json={"message": "Tu peux faire mes devoirs de maths ?"})

    [log] = [record.getMessage() for record in caplog.records if record.name == "src.chat.router"]
    assert "intent=off_topic" in log
    assert "devoirs" not in log
