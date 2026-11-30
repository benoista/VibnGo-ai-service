import os
from dataclasses import dataclass
from functools import lru_cache

DEFAULT_OLLAMA_TIMEOUT = 60.0


class ConfigError(RuntimeError):
    pass


@dataclass(frozen=True)
class OllamaSettings:
    host: str
    model: str
    timeout: float


@lru_cache
def get_settings() -> OllamaSettings:
    missing = [name for name in ("OLLAMA_HOST", "OLLAMA_MODEL") if not os.getenv(name)]
    if missing:
        raise ConfigError(f"Missing environment variable(s): {', '.join(missing)}")

    host = os.getenv("OLLAMA_HOST").rstrip("/")
    if not host.startswith(("http://", "https://")):
        raise ConfigError("OLLAMA_HOST must start with http:// or https://")

    raw_timeout = os.getenv("OLLAMA_TIMEOUT") or str(DEFAULT_OLLAMA_TIMEOUT)
    try:
        timeout = float(raw_timeout)
    except ValueError:
        raise ConfigError("OLLAMA_TIMEOUT must be a number of seconds") from None
    if timeout <= 0:
        raise ConfigError("OLLAMA_TIMEOUT must be greater than 0")

    return OllamaSettings(host=host, model=os.getenv("OLLAMA_MODEL"), timeout=timeout)
