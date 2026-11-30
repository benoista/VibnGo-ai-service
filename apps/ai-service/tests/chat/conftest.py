import json
import httpx
import pytest
from fastapi.testclient import TestClient
from main import app

OLLAMA_HOST = "http://ollama.test"
OLLAMA_MODEL = "mistral"


class FakeOllama:
    def __init__(self):
        self.requests = []
        self.status_code = 200
        self.payload = {"model": OLLAMA_MODEL, "response": "Bonjour", "done": True}

    def handle(self, request: httpx.Request) -> httpx.Response:
        self.requests.append(
            {
                "method": request.method,
                "url": str(request.url),
                "json": json.loads(request.content),
                "timeout": request.extensions["timeout"],
            }
        )
        return httpx.Response(self.status_code, json=self.payload)


@pytest.fixture
def fake_ollama(monkeypatch):
    fake = FakeOllama()
    real_async_client = httpx.AsyncClient

    def async_client(*args, **kwargs):
        return real_async_client(*args, transport=httpx.MockTransport(fake.handle), **kwargs)

    monkeypatch.setenv("OLLAMA_HOST", OLLAMA_HOST)
    monkeypatch.setenv("OLLAMA_MODEL", OLLAMA_MODEL)
    monkeypatch.setattr("src.chat.ollama_client.httpx.AsyncClient", async_client)
    return fake


@pytest.fixture
def client():
    return TestClient(app, raise_server_exceptions=False)
