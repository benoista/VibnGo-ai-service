import json
import httpx
import pytest
from fastapi.testclient import TestClient
from main import app
from src.chat.config import get_settings
from src.chat.preferences import PREFERENCES_PROMPT
from src.chat.summary import SUMMARY_PROMPT

OLLAMA_HOST = "http://ollama.test"
OLLAMA_MODEL = "mistral"


class FakeOllama:
    """Simulates Ollama. Summary, preference extraction and classification requests are recorded apart
    from the reply requests, and recognized by their system prompt or JSON format."""

    def __init__(self):
        self.requests = []
        self.summary_requests = []
        self.summary_contents = ["Résumé de la conversation."]
        self.summary_error = None
        self.summary_status = 200
        self.preference_requests = []
        self.preference_content = '{"preferences": []}'
        self.preference_error = None
        self.preference_status = 200
        self.classification_requests = []
        self.classification_content = '{"intent": "recommendation"}'
        self.classification_error = None
        self.classification_status = 200
        self.status_code = 200
        self.payload = {
            "model": OLLAMA_MODEL,
            "message": {"role": "assistant", "content": "Bonjour"},
            "done": True,
        }
        self.content = None
        self.error = None
        self.echo = False

    def handle(self, request: httpx.Request) -> httpx.Response:
        recorded = {
            "method": request.method,
            "url": str(request.url),
            "json": json.loads(request.content),
            "timeout": request.extensions["timeout"],
        }
        system = recorded["json"]["messages"][0]["content"]
        if system.startswith(SUMMARY_PROMPT):
            kind = "summary"
        elif system.startswith(PREFERENCES_PROMPT):
            kind = "preference"
        elif "format" in recorded["json"]:
            kind = "classification"
        else:
            kind = "reply"
        if self.error is not None:
            (self.requests if kind == "reply" else getattr(self, f"{kind}_requests")).append(recorded)
            raise self.error("simulated", request=request)
        if kind == "summary":
            self.summary_requests.append(recorded)
            if self.summary_error is not None:
                raise self.summary_error("simulated", request=request)
            # One content per successive summary request, the last one repeated.
            content = self.summary_contents[min(len(self.summary_requests), len(self.summary_contents)) - 1]
            if callable(content):
                content = content(recorded["json"])
            return httpx.Response(self.summary_status, json={"message": {"role": "assistant", "content": content}})
        if kind in ("preference", "classification"):
            getattr(self, f"{kind}_requests").append(recorded)
            if getattr(self, f"{kind}_error") is not None:
                raise getattr(self, f"{kind}_error")("simulated", request=request)
            return httpx.Response(
                getattr(self, f"{kind}_status"),
                json={"message": {"role": "assistant", "content": getattr(self, f"{kind}_content")}},
            )
        self.requests.append(recorded)
        if self.error is not None:
            raise self.error("simulated", request=request)
        if self.echo:
            message = json.loads(request.content)["messages"][-1]["content"]
            return httpx.Response(200, json={"message": {"role": "assistant", "content": message}})
        if self.content is not None:
            return httpx.Response(self.status_code, content=self.content)
        return httpx.Response(self.status_code, json=self.payload)


@pytest.fixture(autouse=True)
def ollama_env(monkeypatch):
    monkeypatch.setenv("OLLAMA_HOST", OLLAMA_HOST)
    monkeypatch.setenv("OLLAMA_MODEL", OLLAMA_MODEL)
    monkeypatch.delenv("OLLAMA_TIMEOUT", raising=False)
    # main.py loads the developer's .env, where debug mode may be on.
    monkeypatch.delenv("CHAT_DEBUG", raising=False)
    get_settings.cache_clear()
    yield
    get_settings.cache_clear()


@pytest.fixture
def fake_ollama(monkeypatch):
    fake = FakeOllama()
    real_async_client = httpx.AsyncClient

    def async_client(*args, **kwargs):
        return real_async_client(*args, transport=httpx.MockTransport(fake.handle), **kwargs)

    monkeypatch.setattr("src.chat.ollama_client.httpx.AsyncClient", async_client)
    return fake


@pytest.fixture
def client():
    with TestClient(app, raise_server_exceptions=False) as test_client:
        yield test_client
