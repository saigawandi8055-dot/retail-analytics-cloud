from datetime import datetime, timedelta, timezone
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.api.datasets import _get_col_map, _get_dataset_or_404, _load_active_df
from app.api.deps import AuthContext, get_current_context
from app.core.config import settings
from app.core.database import get_db
from app.models.db_models import AIConversation, AIMessage
from app.services.ai_assistant import generate_assistant_response
from app.services.ai_providers import get_provider_chain

router = APIRouter(prefix="/api/assistant", tags=["AI Assistant"])


class ChatRequest(BaseModel):
    dataset_id: Optional[str] = None
    question: str = Field(min_length=1, max_length=4000)
    conversation_id: Optional[str] = None


@router.get("/status")
def assistant_status(ctx: AuthContext = Depends(get_current_context), db: Session = Depends(get_db)):
    configured = [p.name for p in get_provider_chain() if p.is_configured()]
    limit = (
        settings.AI_GUEST_MAX_MESSAGES_PER_HOUR
        if ctx.is_guest
        else settings.AI_REGISTERED_MAX_MESSAGES_PER_HOUR
    )
    one_hour_ago = datetime.now(timezone.utc) - timedelta(hours=1)
    used_last_hour = (
        db.query(AIMessage)
        .join(AIConversation, AIMessage.conversation_id == AIConversation.id)
        .filter(
            AIConversation.workspace_id == ctx.workspace.id,
            AIMessage.role == "user",
            AIMessage.created_at >= one_hour_ago,
        )
        .count()
    )
    return {
        "general_ai_available": len(configured) > 0,
        "primary_provider": configured[0] if configured else None,
        "configured_providers": configured,
        "usage": {
            "used_last_hour": used_last_hour,
            "limit_per_hour": limit,
            "remaining": max(0, limit - used_last_hour),
        },
    }


@router.post("/chat")
async def chat_with_assistant(
    req: ChatRequest,
    ctx: AuthContext = Depends(get_current_context),
    db: Session = Depends(get_db),
):
    # Enforce configurable per-workspace hourly AI usage limit
    limit = (
        settings.AI_GUEST_MAX_MESSAGES_PER_HOUR
        if ctx.is_guest
        else settings.AI_REGISTERED_MAX_MESSAGES_PER_HOUR
    )
    one_hour_ago = datetime.now(timezone.utc) - timedelta(hours=1)
    used_last_hour = (
        db.query(AIMessage)
        .join(AIConversation, AIMessage.conversation_id == AIConversation.id)
        .filter(
            AIConversation.workspace_id == ctx.workspace.id,
            AIMessage.role == "user",
            AIMessage.created_at >= one_hour_ago,
        )
        .count()
    )
    if used_last_hour >= limit:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail=f"AI usage limit reached ({limit} messages/hour for this workspace). Please wait before sending more messages.",
        )

    df = None
    col_map = None
    ds_id = None

    if req.dataset_id:
        ds = _get_dataset_or_404(req.dataset_id, ctx.workspace.id, db)
        df = _load_active_df(ds)
        col_map = _get_col_map(ds)
        ds_id = ds.id

    conv: Optional[AIConversation] = None
    history = []
    if req.conversation_id:
        conv = (
            db.query(AIConversation)
            .filter(
                AIConversation.id == req.conversation_id,
                AIConversation.workspace_id == ctx.workspace.id,
            )
            .first()
        )
        if conv:
            history = [{"role": m.role, "content": m.content} for m in conv.messages]

    if not conv:
        conv = AIConversation(
            workspace_id=ctx.workspace.id,
            dataset_id=ds_id,
            title=req.question[:80],
        )
        db.add(conv)
        db.flush()

    result = await generate_assistant_response(req.question, df=df, col_map=col_map, history=history)

    db.add(AIMessage(conversation_id=conv.id, role="user", content=req.question))
    db.add(
        AIMessage(
            conversation_id=conv.id,
            role="assistant",
            content=result["answer"],
            metadata_json={
                "mode": result["mode"],
                "provider": result.get("provider"),
                "fallback_used": result.get("fallback_used", False),
                "general_ai_available": result["general_ai_available"],
                "used_dataset_context": result["used_dataset_context"],
                "follow_up_questions": result["follow_up_questions"],
            },
        )
    )
    db.commit()

    return {
        "conversation_id": conv.id,
        "answer": result["answer"],
        "mode": result["mode"],
        "provider": result.get("provider"),
        "fallback_used": result.get("fallback_used", False),
        "general_ai_available": result["general_ai_available"],
        "used_dataset_context": result["used_dataset_context"],
        "follow_up_questions": result["follow_up_questions"],
    }


@router.get("/conversations")
def list_conversations(
    ctx: AuthContext = Depends(get_current_context),
    db: Session = Depends(get_db),
):
    convs = (
        db.query(AIConversation)
        .filter(AIConversation.workspace_id == ctx.workspace.id)
        .order_by(AIConversation.created_at.desc())
        .limit(30)
        .all()
    )
    return [
        {
            "id": c.id,
            "dataset_id": c.dataset_id,
            "title": c.title,
            "created_at": c.created_at.isoformat(),
        }
        for c in convs
    ]


@router.get("/conversations/{conversation_id}")
def get_conversation_messages(
    conversation_id: str,
    ctx: AuthContext = Depends(get_current_context),
    db: Session = Depends(get_db),
):
    conv = (
        db.query(AIConversation)
        .filter(
            AIConversation.id == conversation_id,
            AIConversation.workspace_id == ctx.workspace.id,
        )
        .first()
    )
    if not conv:
        raise HTTPException(status_code=404, detail="Conversation not found.")
    return {
        "id": conv.id,
        "title": conv.title,
        "messages": [
            {
                "id": m.id,
                "role": m.role,
                "content": m.content,
                "metadata": m.metadata_json,
                "created_at": m.created_at.isoformat(),
            }
            for m in conv.messages
        ],
    }
