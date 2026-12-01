from src.chat import ollama_client
from src.chat.config import OllamaSettings
from src.chat.intents import classify
from src.chat.privacy import Masker
from src.chat.prompts import GENERATION_OPTIONS, build_messages
from src.chat.schemas import ChatRequest, ChatResponse


async def reply(request: ChatRequest, settings: OllamaSettings) -> ChatResponse:
    masker = Masker()
    intent = await classify(request, masker, settings)
    content = await ollama_client.chat(build_messages(request, masker, intent), GENERATION_OPTIONS, settings)
    # The model may repeat a token, for example to confirm a phone number given by the user.
    return ChatResponse(reply=masker.unmask(content), intent=intent)
