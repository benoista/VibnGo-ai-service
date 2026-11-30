from src.chat import ollama_client
from src.chat.schemas import ChatRequest


async def reply(request: ChatRequest):
    return await ollama_client.generate(request.prompt)
