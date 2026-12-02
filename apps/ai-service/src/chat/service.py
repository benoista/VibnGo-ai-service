import asyncio
import re

from src.chat import ollama_client
from src.chat.config import OllamaSettings
from src.chat.intents import classify
from src.chat.preferences import extract_preferences
from src.chat.privacy import Masker
from src.chat.prompts import GENERATION_OPTIONS, build_messages
from src.chat.schemas import MAX_SUMMARY_LENGTH, ChatRequest, ChatResponse
from src.chat.summary import summarize

# A sentence end, with its closing quotes or brackets (French puts a space before »), followed by a space or
# the end of the text. Not after a digit, to keep list numbers ("1. ").
SENTENCE_END = re.compile(r"(?<!\d)[.!?…](?:\s?[»\"”)\]])*(?=\s|$)")


def trim_to_last_sentence(text: str) -> str:
    """Cuts a reply stopped at num_predict after its last complete sentence."""
    ends = list(SENTENCE_END.finditer(text))
    if not ends:
        return f"{text.rstrip()}…"
    return text[: ends[-1].end()]


async def reply(request: ChatRequest, settings: OllamaSettings) -> ChatResponse:
    masker = Masker()
    summary = await summarize(request, masker, settings)
    context = request
    if summary:
        context = request.model_copy(
            update={"history": request.history[summary.summarized_messages :], "summary": summary.text}
        )
    # Both only read the last message: Ollama can run them in parallel when OLLAMA_NUM_PARALLEL allows it.
    intent, preferences = await asyncio.gather(
        classify(request, masker, settings), extract_preferences(request, masker, settings)
    )
    generated = await ollama_client.generate(build_messages(context, masker, intent), GENERATION_OPTIONS, settings)
    content = trim_to_last_sentence(generated.content) if generated.truncated else generated.content
    # The model may repeat a token, for example to confirm a phone number given by the user.
    response = ChatResponse(
        reply=masker.unmask(content), intent=intent, summary=request.summary, extracted_preferences=preferences
    )
    if summary:
        # The caller sends the summary back on the next turn, where it must pass validation.
        response.summary = masker.unmask(summary.text)[:MAX_SUMMARY_LENGTH].rstrip()
        response.summarized_messages = summary.summarized_messages
    return response
