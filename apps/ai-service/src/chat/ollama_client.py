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


async def chat(
    messages: list[dict], options: dict, settings: OllamaSettings, response_format: dict | None = None
) -> str:
    try:
        async with httpx.AsyncClient() as client:
            payload = {"model": settings.model, "messages": messages, "options": options, "stream": False}
            if response_format is not None:
                payload["format"] = response_format
            response = await client.post(
                f"{settings.host}/api/chat",
                json=payload,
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
    message = data.get("message") if isinstance(data, dict) else None
    content = message.get("content") if isinstance(message, dict) else None
    if not isinstance(content, str) or not content.strip():
        raise OllamaResponseError("Ollama response has no text")
    return content.strip()
