from contextlib import asynccontextmanager

from fastapi import APIRouter, Depends, FastAPI, HTTPException

from src.chat import service
from src.chat.config import OllamaSettings, get_settings
from src.chat.ollama_client import (
    OllamaError,
    OllamaResponseError,
    OllamaTimeoutError,
    OllamaUnavailableError,
)
from src.chat.schemas import ChatRequest, ChatResponse

ERRORS = {
    OllamaUnavailableError: (503, "The chat service is unavailable."),
    OllamaTimeoutError: (504, "The chat service did not respond in time."),
    OllamaResponseError: (502, "The chat service returned an invalid response."),
}


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Fail at startup rather than on the first /chat call.
    get_settings()
    yield


router = APIRouter(lifespan=lifespan)


@router.post("/chat", response_model=ChatResponse)
async def chat(request: ChatRequest, settings: OllamaSettings = Depends(get_settings)):
    try:
        return await service.reply(request, settings)
    except OllamaError as error:
        status_code, detail = ERRORS[type(error)]
        raise HTTPException(status_code=status_code, detail=detail) from error
