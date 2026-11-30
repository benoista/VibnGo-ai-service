import pytest
from fastapi.testclient import TestClient
from main import app
from src.chat.config import ConfigError, OllamaSettings, get_settings


def test_settings_default_timeout():
    assert get_settings() == OllamaSettings(host="http://ollama.test", model="mistral", timeout=60.0)


def test_settings_strip_trailing_slash(monkeypatch):
    monkeypatch.setenv("OLLAMA_HOST", "http://ollama.test/")

    assert get_settings().host == "http://ollama.test"


@pytest.mark.parametrize("name", ["OLLAMA_HOST", "OLLAMA_MODEL"])
def test_settings_require_variable(monkeypatch, name):
    monkeypatch.setenv(name, "")

    with pytest.raises(ConfigError, match=name):
        get_settings()


def test_settings_list_every_missing_variable(monkeypatch):
    monkeypatch.delenv("OLLAMA_HOST")
    monkeypatch.delenv("OLLAMA_MODEL")

    with pytest.raises(ConfigError, match="OLLAMA_HOST, OLLAMA_MODEL"):
        get_settings()


def test_settings_reject_host_without_scheme(monkeypatch):
    monkeypatch.setenv("OLLAMA_HOST", "localhost:11434")

    with pytest.raises(ConfigError, match="OLLAMA_HOST"):
        get_settings()


@pytest.mark.parametrize("value", ["abc", "0", "-5"])
def test_settings_reject_invalid_timeout(monkeypatch, value):
    monkeypatch.setenv("OLLAMA_TIMEOUT", value)

    with pytest.raises(ConfigError, match="OLLAMA_TIMEOUT"):
        get_settings()


def test_startup_fails_when_variable_is_missing(monkeypatch):
    monkeypatch.setenv("OLLAMA_MODEL", "")

    with pytest.raises(ConfigError, match="OLLAMA_MODEL"):
        with TestClient(app):
            pass
