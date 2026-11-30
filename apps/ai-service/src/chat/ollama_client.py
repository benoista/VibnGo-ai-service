import httpx
from src.chat.config import OllamaSettings


class OllamaError(Exception):
    pass


class OllamaUnavailableError(OllamaError):
    pass


class OllamaTimeoutError(OllamaError):
    pass


class OllamaResponseError(OllamaError):
    pass


async def generate(prompt: str, settings: OllamaSettings):
    try:
        async with httpx.AsyncClient() as client:
            response = await client.post(
                f"{settings.host}/api/generate",
                json={"model": settings.model, "prompt": prompt, "stream": False},
                timeout=settings.timeout,
            )
    except httpx.TimeoutException as error:
        raise OllamaTimeoutError() from error
    except httpx.ConnectError as error:
        raise OllamaUnavailableError() from error
    except httpx.HTTPError as error:
        raise OllamaResponseError() from error

    # A missing model is reported by Ollama as a 404.
    if response.is_error:
        raise OllamaResponseError(f"Ollama returned HTTP {response.status_code}")

    try:
        data = response.json()
    except ValueError as error:
        raise OllamaResponseError("Ollama returned invalid JSON") from error
    if not isinstance(data, dict) or not isinstance(data.get("response"), str):
        raise OllamaResponseError("Ollama response has no text")
    return data
