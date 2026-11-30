from src.chat import ollama_client
from src.chat.config import OllamaSettings
from src.chat.prompts import GENERATION_OPTIONS, build_messages
from src.chat.schemas import ChatRequest, ChatResponse


async def reply(request: ChatRequest, settings: OllamaSettings) -> ChatResponse:
    content = await ollama_client.chat(build_messages(request), GENERATION_OPTIONS, settings)
    return ChatResponse(reply=content)
