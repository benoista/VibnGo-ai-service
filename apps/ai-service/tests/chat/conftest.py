import json
import httpx
import pytest
from fastapi.testclient import TestClient
from main import app
from src.chat.config import get_settings

OLLAMA_HOST = "http://ollama.test"
OLLAMA_MODEL = "mistral"


class FakeOllama:
    """Simulates Ollama. Classification requests (sent with a JSON format) are recorded apart."""

    def __init__(self):
        self.requests = []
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
        if self.error is not None:
            (self.classification_requests if "format" in recorded["json"] else self.requests).append(recorded)
            raise self.error("simulated", request=request)
        if "format" in recorded["json"]:
            self.classification_requests.append(recorded)
            if self.classification_error is not None:
                raise self.classification_error("simulated", request=request)
            return httpx.Response(
                self.classification_status,
                json={"message": {"role": "assistant", "content": self.classification_content}},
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
