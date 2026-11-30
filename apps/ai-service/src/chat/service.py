from src.chat import ollama_client
from src.chat.config import OllamaSettings
from src.chat.schemas import ChatRequest


async def reply(request: ChatRequest, settings: OllamaSettings):
    return await ollama_client.generate(request.prompt, settings)
