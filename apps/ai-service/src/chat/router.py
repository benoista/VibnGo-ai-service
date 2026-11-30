from fastapi import APIRouter
from src.chat import service
from src.chat.schemas import ChatRequest

router = APIRouter()


@router.post("/chat")
async def chat(request: ChatRequest):
    return await service.reply(request)
