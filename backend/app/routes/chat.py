from typing import List, Optional
from fastapi import APIRouter, Depends, Header
from sqlalchemy.orm import Session
from app.database import get_db
from app.models.legal_chat import ChatConversation, ChatMessage
from app.models.user import User
from app.schemas.education import ChatMessageOut, ChatMessageRequest, ChatResponseOut
from app.services.rag_chatbot import generate_chat_reply
from app.utils.security import get_optional_user

router = APIRouter(prefix="/chat", tags=["AI Assistant"])


@router.post("/message", response_model=ChatResponseOut)
async def send_chat_message(
    payload: ChatMessageRequest,
    db: Session = Depends(get_db),
    user: Optional[User] = Depends(get_optional_user),
    x_guest_session: Optional[str] = Header(default=None),
):
    conv = None
    if payload.conversation_id:
        q = db.query(ChatConversation).filter(ChatConversation.id == payload.conversation_id)
        if user:
            q = q.filter(ChatConversation.user_id == user.id)
        elif x_guest_session:
            q = q.filter(ChatConversation.session_key == x_guest_session)
        conv = q.first()

    if conv is None:
        conv = ChatConversation(
            user_id=user.id if user else None,
            session_key=x_guest_session if not user else None,
            title=payload.message[:60].strip() or "SafeNet AI Session",
            language=payload.language,
        )
        db.add(conv)
        db.flush()

    user_msg = ChatMessage(
        conversation_id=conv.id,
        role="user",
        content=payload.message.strip(),
        citations=[],
        mode_used="user_input",
    )
    db.add(user_msg)
    db.flush()

    history_rows = (
        db.query(ChatMessage)
        .filter(ChatMessage.conversation_id == conv.id, ChatMessage.id != user_msg.id)
        .order_by(ChatMessage.created_at.desc(), ChatMessage.id.desc())
        .limit(8)
        .all()
    )
    chat_history = [{"role": r.role, "content": r.content} for r in reversed(history_rows)]

    consent = payload.external_ai_consent or bool(
        user and user.preferences and user.preferences.external_ai_consent
    )

    ai_res = await generate_chat_reply(
        db=db,
        user_message=payload.message,
        language=payload.language,
        detection_context=payload.detection_context,
        external_ai_consent=consent,
        chat_history=chat_history,
    )

    bot_msg = ChatMessage(
        conversation_id=conv.id,
        role="assistant",
        content=ai_res["content"],
        citations=ai_res["citations"],
        mode_used=ai_res["mode_used"],
    )
    db.add(bot_msg)
    db.commit()
    db.refresh(bot_msg)

    return ChatResponseOut(
        conversation_id=conv.id,
        reply=ChatMessageOut(
            id=bot_msg.id,
            role=bot_msg.role,
            content=bot_msg.content,
            citations=bot_msg.citations or [],
            mode_used=bot_msg.mode_used,
            created_at=bot_msg.created_at,
        ),
        suggested_questions=ai_res["suggested_questions"],
    )


@router.get("/history", response_model=List[ChatMessageOut])
def get_chat_history(
    conversation_id: Optional[int] = None,
    db: Session = Depends(get_db),
    user: Optional[User] = Depends(get_optional_user),
    x_guest_session: Optional[str] = Header(default=None),
):
    q = db.query(ChatConversation)
    if user:
        q = q.filter(ChatConversation.user_id == user.id)
    elif x_guest_session:
        q = q.filter(ChatConversation.session_key == x_guest_session)
    else:
        return []

    if conversation_id:
        q = q.filter(ChatConversation.id == conversation_id)
    conv = q.order_by(ChatConversation.updated_at.desc()).first()
    if not conv:
        return []

    msgs = (
        db.query(ChatMessage)
        .filter(ChatMessage.conversation_id == conv.id)
        .order_by(ChatMessage.created_at.asc())
        .all()
    )
    return [
        ChatMessageOut(
            id=m.id,
            role=m.role,
            content=m.content,
            citations=m.citations or [],
            mode_used=m.mode_used,
            created_at=m.created_at,
        )
        for m in msgs
    ]


@router.delete("/history")
def clear_chat_history(
    db: Session = Depends(get_db),
    user: Optional[User] = Depends(get_optional_user),
    x_guest_session: Optional[str] = Header(default=None),
):
    q = db.query(ChatConversation)
    if user:
        q = q.filter(ChatConversation.user_id == user.id)
    elif x_guest_session:
        q = q.filter(ChatConversation.session_key == x_guest_session)
    else:
        return {"message": "No chat history to clear."}

    for conv in q.all():
        db.delete(conv)
    db.commit()
    return {"message": "Chat history cleared."}
