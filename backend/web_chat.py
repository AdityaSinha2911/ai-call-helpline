"""Public web-chat API and protected transcript endpoints."""
import uuid
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field
from backend.main import QueryRequest, handle_query
from backend.guards.topic_guard import detect_intent
from backend.web_chat_store import (
    ensure_conversation, add_message, create_demo_ticket,
    list_conversations, get_conversation
)

router = APIRouter(tags=["Web Demo"])

class WebChatRequest(BaseModel):
    message: str = Field(min_length=2, max_length=800)
    conversation_id: str | None = None

@router.post("/web-chat")
async def web_chat(data: WebChatRequest):
    # Public showcase uses synthetic/general queries only; never expose personal student records.
    import re
    if re.search(r"\\b\\d{8}\\b", data.message):
        raise HTTPException(status_code=400, detail="Do not enter a student registration number in this public demo.")
    conversation_id = data.conversation_id or str(uuid.uuid4())
    if len(conversation_id) > 64:
        raise HTTPException(status_code=400, detail="Invalid conversation ID")
    ensure_conversation(conversation_id)
    previous = get_conversation(conversation_id)
    history = []
    if previous:
        history = [
            {"role": item["role"], "content": item["content"]}
            for item in previous["messages"][-8:]
        ]
    add_message(conversation_id, "user", data.message)
    result = await handle_query(QueryRequest(
        query=data.message,
        session_id=conversation_id,
        chat_history=history
    ))
    answer = result.answer
    ticket_id = None
    try:
        intent = detect_intent(data.message)
        if intent.get("needs_ticket"):
            ticket_id = create_demo_ticket(conversation_id, data.message)
            answer += f" Demo support ticket #{ticket_id} has been recorded."
    except Exception:
        ticket_id = None
    add_message(
        conversation_id, "assistant", answer,
        blocked=result.blocked, topic=result.topic
    )
    return {
        "conversation_id": conversation_id,
        "answer": answer,
        "blocked": result.blocked,
        "block_reason": result.block_reason,
        "topic": result.topic,
        "processing_ms": result.processing_ms,
        "ticket_id": ticket_id
    }

@router.get("/admin/web-conversations")
def admin_web_conversations(limit: int = 100):
    return list_conversations(limit)

@router.get("/admin/web-conversations/{conversation_id}")
def admin_web_conversation_detail(conversation_id: str):
    result = get_conversation(conversation_id)
    if not result:
        raise HTTPException(status_code=404, detail="Conversation not found")
    return result
