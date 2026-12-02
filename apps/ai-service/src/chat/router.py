import logging
import time
from contextlib import asynccontextmanager

from fastapi import APIRouter, Depends, FastAPI, HTTPException
from fastapi.responses import JSONResponse

from src.chat import service
from src.chat.config import OllamaSettings, get_settings
from src.chat.debug import DEBUG_ENV, build_debug, debug_enabled
from src.chat.ollama_client import (
    OllamaError,
    OllamaResponseError,
    OllamaTimeoutError,
    OllamaUnavailableError,
    trace,
)
from src.chat.schemas import ChatRequest, ChatResponse

# Metadata only: message contents, history and summaries are never logged.
logger = logging.getLogger(__name__)

ERRORS = {
    OllamaUnavailableError: (503, "The chat service is unavailable."),
    OllamaTimeoutError: (504, "The chat service did not respond in time."),
    OllamaResponseError: (502, "The chat service returned an invalid response."),
}


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Fail at startup rather than on the first /chat call.
    get_settings()
    if debug_enabled():
        logger.warning("%s is enabled: /chat responses include what is sent to the model. Never use it in production.", DEBUG_ENV)
    yield


router = APIRouter(lifespan=lifespan)


@router.post("/chat", response_model=ChatResponse)
async def chat(request: ChatRequest, settings: OllamaSettings = Depends(get_settings)):
    start = time.perf_counter()
    calls = [] if debug_enabled() else None
    token = trace.set(calls)
    try:
        response = await service.reply(request, settings)
    except OllamaError as error:
        status_code, detail = ERRORS[type(error)]
        log_chat(start, status_code, intent=None, summarized_messages=0, error=type(error).__name__)
        if calls is not None:
            return JSONResponse(status_code=status_code, content={"detail": detail, "debug": build_debug(calls)})
        raise HTTPException(status_code=status_code, detail=detail) from error
    finally:
        trace.reset(token)
    log_chat(start, 200, intent=response.intent, summarized_messages=response.summarized_messages)
    if calls is not None:
        return JSONResponse(content={**response.model_dump(), "debug": build_debug(calls)})
    return response


def log_chat(
    start: float, status_code: int, intent: str | None, summarized_messages: int, error: str | None = None
) -> None:
    duration_ms = round((time.perf_counter() - start) * 1000)
    logger.info(
        "chat status=%s duration_ms=%s intent=%s summarized_messages=%s error=%s",
        status_code,
        duration_ms,
        intent,
        summarized_messages,
        error,
    )
