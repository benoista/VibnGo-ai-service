import httpx
import pytest
from src.chat.config import get_settings
from tests.chat.conftest import OLLAMA_HOST, OLLAMA_MODEL


def test_chat_forwards_prompt_to_ollama_generate(client, fake_ollama):
    client.post("/chat", json={"prompt": "Une ville calme ?"})

    assert fake_ollama.requests == [
        {
            "method": "POST",
            "url": f"{OLLAMA_HOST}/api/generate",
            "json": {"model": OLLAMA_MODEL, "prompt": "Une ville calme ?", "stream": False},
            "timeout": {"connect": 60.0, "read": 60.0, "write": 60.0, "pool": 60.0},
        }
    ]


def test_chat_returns_raw_ollama_response(client, fake_ollama):
    fake_ollama.payload = {"model": OLLAMA_MODEL, "response": "Gand", "done": True, "context": [1, 2]}

    response = client.post("/chat", json={"prompt": "Une ville calme ?"})

    assert response.status_code == 200
    assert response.json() == fake_ollama.payload


def test_chat_accepts_empty_prompt(client, fake_ollama):
    response = client.post("/chat", json={"prompt": ""})

    assert response.status_code == 200
    assert fake_ollama.requests[0]["json"]["prompt"] == ""


def test_chat_requires_prompt(client, fake_ollama):
    response = client.post("/chat", json={"message": "Une ville calme ?"})

    assert response.status_code == 422
    assert fake_ollama.requests == []


def test_chat_uses_configured_timeout(client, fake_ollama, monkeypatch):
    monkeypatch.setenv("OLLAMA_TIMEOUT", "12.5")
    get_settings.cache_clear()

    client.post("/chat", json={"prompt": "Une ville calme ?"})

    assert fake_ollama.requests[0]["timeout"]["read"] == 12.5


@pytest.mark.parametrize(
    ("error", "status_code", "detail"),
    [
        (httpx.ConnectError, 503, "The chat service is unavailable."),
        (httpx.ConnectTimeout, 504, "The chat service did not respond in time."),
        (httpx.ReadTimeout, 504, "The chat service did not respond in time."),
        (httpx.RemoteProtocolError, 502, "The chat service returned an invalid response."),
    ],
)
def test_chat_maps_transport_errors(client, fake_ollama, error, status_code, detail):
    fake_ollama.error = error

    response = client.post("/chat", json={"prompt": "Une ville calme ?"})

    assert response.status_code == status_code
    assert response.json() == {"detail": detail}


def test_chat_returns_502_when_model_is_missing(client, fake_ollama):
    fake_ollama.status_code = 404
    fake_ollama.payload = {"error": f"model '{OLLAMA_MODEL}' not found"}

    response = client.post("/chat", json={"prompt": "Une ville calme ?"})

    assert response.status_code == 502
    assert response.json() == {"detail": "The chat service returned an invalid response."}


def test_chat_returns_502_when_ollama_returns_server_error(client, fake_ollama):
    fake_ollama.status_code = 500
    fake_ollama.payload = {"error": "out of memory"}

    response = client.post("/chat", json={"prompt": "Une ville calme ?"})

    assert response.status_code == 502


@pytest.mark.parametrize(
    "content",
    [b"pas du json", b"[]", b'{"done": true}', b'{"response": 42}'],
)
def test_chat_returns_502_when_ollama_response_is_invalid(client, fake_ollama, content):
    fake_ollama.content = content

    response = client.post("/chat", json={"prompt": "Une ville calme ?"})

    assert response.status_code == 502
    assert response.json() == {"detail": "The chat service returned an invalid response."}


def test_chat_error_messages_hide_internal_details(client, fake_ollama):
    fake_ollama.status_code = 404
    fake_ollama.payload = {"error": f"model '{OLLAMA_MODEL}' not found"}

    body = client.post("/chat", json={"prompt": "Une ville calme ?"}).text

    assert OLLAMA_HOST not in body
    assert "ollama.test" not in body
    assert "model" not in body
    assert "404" not in body
