from src.chat import ollama_client
from src.chat.config import OllamaSettings
from src.chat.intents import classify
from src.chat.privacy import Masker
from src.chat.prompts import GENERATION_OPTIONS, build_messages
from src.chat.schemas import MAX_SUMMARY_LENGTH, ChatRequest, ChatResponse
from src.chat.summary import summarize


async def reply(request: ChatRequest, settings: OllamaSettings) -> ChatResponse:
    masker = Masker()
    summary = await summarize(request, masker, settings)
    context = request
    if summary:
        context = request.model_copy(
            update={"history": request.history[summary.summarized_messages :], "summary": summary.text}
        )
    intent = await classify(request, masker, settings)
    content = await ollama_client.chat(build_messages(context, masker, intent), GENERATION_OPTIONS, settings)
    # The model may repeat a token, for example to confirm a phone number given by the user.
    response = ChatResponse(reply=masker.unmask(content), intent=intent, summary=request.summary)
    if summary:
        # The caller sends the summary back on the next turn, where it must pass validation.
        response.summary = masker.unmask(summary.text)[:MAX_SUMMARY_LENGTH].rstrip()
        response.summarized_messages = summary.summarized_messages
    return response
