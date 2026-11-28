from fastapi import APIRouter

from ..chat_service import answer
from ..schemas import ChatRequest, ChatResponse

router = APIRouter(prefix="/api/chat", tags=["chat"])


@router.post("", response_model=ChatResponse)
def chat_endpoint(payload: ChatRequest):
    return answer(payload.message, payload.topic_id)
