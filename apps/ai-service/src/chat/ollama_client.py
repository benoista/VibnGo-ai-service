import time
from contextvars import ContextVar
from dataclasses import dataclass

import httpx

from src.chat.config import OllamaSettings

# Debug mode only: when a list is set, each call appends what was sent to Ollama and what it answered.
# asyncio.gather copies the context, so calls made in parallel append to the same list.
trace: ContextVar[list[dict] | None] = ContextVar("trace", default=None)


class OllamaError(Exception):
    pass


class OllamaUnavailableError(OllamaError):
    pass


class OllamaTimeoutError(OllamaError):
    pass


class OllamaResponseError(OllamaError):
    pass


@dataclass(frozen=True)
class OllamaReply:
    content: str
    # True when the model stopped at num_predict, possibly in the middle of a word.
    truncated: bool


async def chat(
    messages: list[dict], options: dict, settings: OllamaSettings, response_format: dict | None = None
) -> str:
    return (await generate(messages, options, settings, response_format)).content


async def generate(
    messages: list[dict], options: dict, settings: OllamaSettings, response_format: dict | None = None
) -> OllamaReply:
    calls = trace.get()
    if calls is None:
        return await _generate(messages, options, settings, response_format)
    call = {
        "messages": messages,
        "options": options,
        "format": response_format,
        "output": None,
        "truncated": None,
        "error": None,
    }
    calls.append(call)
    start = time.perf_counter()
    try:
        reply = await _generate(messages, options, settings, response_format)
    except OllamaError as error:
        call["error"] = type(error).__name__
        raise
    finally:
        call["duration_ms"] = round((time.perf_counter() - start) * 1000)
    call["output"], call["truncated"] = reply.content, reply.truncated
    return reply


async def _generate(
    messages: list[dict], options: dict, settings: OllamaSettings, response_format: dict | None
) -> OllamaReply:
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
    return OllamaReply(content=content.strip(), truncated=data.get("done_reason") == "length")
