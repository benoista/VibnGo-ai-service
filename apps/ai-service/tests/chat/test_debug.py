import json
import logging
import httpx
import pytest
from src.chat.debug import debug_enabled
from src.chat.prompts import GENERATION_OPTIONS

EMAIL = "jean.dupont@gmail.com"


def make_history(count: int) -> list[dict]:
    return [
        {"role": "user" if index % 2 == 0 else "assistant", "content": f"message {index}"} for index in range(count)
    ]


@pytest.fixture
def debug_on(monkeypatch):
    monkeypatch.setenv("CHAT_DEBUG", "true")


@pytest.mark.parametrize(("value", "expected"), [(None, False), ("", False), ("0", False), ("false", False),
                                                  ("1", True), ("true", True), (" TRUE ", True), ("yes", True)])
def test_debug_enabled(monkeypatch, value, expected):
    if value is None:
        monkeypatch.delenv("CHAT_DEBUG", raising=False)
    else:
        monkeypatch.setenv("CHAT_DEBUG", value)

    assert debug_enabled() is expected


def test_no_debug_by_default(client, fake_ollama, monkeypatch):
    monkeypatch.delenv("CHAT_DEBUG", raising=False)

    response = client.post("/chat", json={"message": "Une ville calme ?", "history": make_history(22)})

    assert "debug" not in response.json()


def test_debug_lists_every_model_call(client, fake_ollama, debug_on):
    fake_ollama.preference_content = '{"preferences": []}'

    response = client.post("/chat", json={"message": "Une ville calme ?", "history": make_history(22)})

    assert response.status_code == 200
    body = response.json()
    assert body["reply"] == "Bonjour"
    calls = body["debug"]["calls"]
    assert [call["kind"] for call in calls] == ["summary", "intent", "preferences", "reply"]
    reply_call = calls[-1]
    assert reply_call["messages"] == fake_ollama.requests[0]["json"]["messages"]
    assert reply_call["options"] == GENERATION_OPTIONS
    assert reply_call["format"] is None
    assert reply_call["output"] == "Bonjour"
    assert reply_call["error"] is None
    assert reply_call["truncated"] is False
    assert isinstance(reply_call["duration_ms"], int)
    assert calls[0]["output"] == "Résumé de la conversation."
    assert calls[1]["output"] == '{"intent": "recommendation"}'


def test_debug_shows_masked_data_as_sent(client, fake_ollama, debug_on):
    response = client.post("/chat", json={"message": f"Écrivez-moi à {EMAIL}"})

    debug = json.dumps(response.json()["debug"], ensure_ascii=False)
    assert EMAIL not in debug
    assert "[email:" in debug


def test_debug_on_error_keeps_generic_detail(client, fake_ollama, debug_on):
    fake_ollama.status_code = 500

    response = client.post("/chat", json={"message": "Une ville calme ?"})

    assert response.status_code == 502
    body = response.json()
    assert body["detail"] == "The chat service returned an invalid response."
    assert body["debug"]["calls"][-1]["kind"] == "reply"
    assert body["debug"]["calls"][-1]["error"] == "OllamaResponseError"


def test_debug_does_not_log_contents(client, fake_ollama, debug_on, caplog):
    caplog.set_level(logging.DEBUG)

    client.post("/chat", json={"message": "Je préfère la mer."})

    logs = "\n".join(record.getMessage() for record in caplog.records)
    assert "mer" not in logs


def test_debug_trace_is_not_shared_between_requests(client, fake_ollama, debug_on):
    client.post("/chat", json={"message": "Premier"})
    response = client.post("/chat", json={"message": "Second"})

    assert len(response.json()["debug"]["calls"]) == 3


def test_unreachable_ollama_with_debug(client, fake_ollama, debug_on):
    fake_ollama.error = httpx.ConnectError

    response = client.post("/chat", json={"message": "Une ville calme ?"})

    assert response.status_code == 503
    assert {call["error"] for call in response.json()["debug"]["calls"]} == {"OllamaUnavailableError"}
