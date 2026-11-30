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


def test_chat_returns_500_when_ollama_fails(client, fake_ollama):
    fake_ollama.status_code = 404
    fake_ollama.payload = {"error": "model not found"}

    response = client.post("/chat", json={"prompt": "Une ville calme ?"})

    assert response.status_code == 500
