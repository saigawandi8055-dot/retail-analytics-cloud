import json
from datetime import datetime, timedelta, timezone
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.api.datasets import _get_col_map, _get_dataset_or_404, _load_active_df
from app.api.deps import AuthContext, get_current_context
from app.core.config import settings
from app.core.database import get_db
from app.models.db_models import AIConversation, AIMessage
from app.services.ai_assistant import generate_assistant_response, stream_assistant_response
from app.services.ai_providers import get_provider_chain

router = APIRouter(prefix="/api/assistant", tags=["AI Assistant"])


class ChatRequest(BaseModel):
    dataset_id: Optional[str] = None
    question: str = Field(min_length=1, max_length=4000)
    conversation_id: Optional[str] = None
    demo_mode: bool = False


def _count_successful_usage_last_hour(workspace_id: str, db: Session) -> int:
    one_hour_ago = datetime.now(timezone.utc) - timedelta(hours=1)
    assistant_msgs = (
        db.query(AIMessage)
        .join(AIConversation, AIMessage.conversation_id == AIConversation.id)
        .filter(
            AIConversation.workspace_id == workspace_id,
            AIMessage.role == "assistant",
            AIMessage.created_at >= one_hour_ago,
        )
        .all()
    )
    return sum(
        1
        for m in assistant_msgs
        if (m.metadata_json or {}).get("mode") not in ("provider_unavailable", "no_provider_configured", "offline_demo")
    )


@router.get("/status")
async def assistant_status(
    force: bool = Query(default=False),
    ctx: AuthContext = Depends(get_current_context),
    db: Session = Depends(get_db),
):
    chain = get_provider_chain()
    provider_checks = [await p.check_health(force=force) for p in chain]
    configured = [p for p in provider_checks if p["configured"]]
    available = [p for p in provider_checks if p["available"]]

    primary = configured[0] if configured else None
    active_provider = available[0] if available else None

    if not configured:
        overall_status = "unconfigured"
    elif active_provider and primary and active_provider["name"] == primary["name"]:
        overall_status = "available"
    elif active_provider:
        overall_status = "fallback_active"
    else:
        overall_status = "unavailable"

    limit = (
        settings.AI_GUEST_MAX_MESSAGES_PER_HOUR
        if ctx.is_guest
        else settings.AI_REGISTERED_MAX_MESSAGES_PER_HOUR
    )
    used_last_hour = _count_successful_usage_last_hour(ctx.workspace.id, db)

    return {
        "overall_status": overall_status,
        "general_ai_available": len(available) > 0,
        "active_provider": active_provider["name"] if active_provider else None,
        "active_model": active_provider["model"] if active_provider else None,
        "primary_provider": primary["name"] if primary else None,
        "configured_providers": [p["name"] for p in configured],
        "providers": provider_checks,
        "usage": {
            "used_last_hour": used_last_hour,
            "limit_per_hour": limit,
            "remaining": max(0, limit - used_last_hour),
        },
    }


def _prepare_chat_context(req: ChatRequest, ctx: AuthContext, db: Session):
    question = req.question.strip()
    if not question:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Question cannot be empty.",
        )

    if not req.demo_mode:
        limit = (
            settings.AI_GUEST_MAX_MESSAGES_PER_HOUR
            if ctx.is_guest
            else settings.AI_REGISTERED_MAX_MESSAGES_PER_HOUR
        )
        used_last_hour = _count_successful_usage_last_hour(ctx.workspace.id, db)
        if used_last_hour >= limit:
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail=f"Application AI rate limit reached ({limit} messages/hour for this workspace). Please wait before sending more messages, or switch to Offline Demo Mode.",
            )

    df = None
    col_map = None
    ds_id = None
    ds_name = "Active Dataset"
    cache_key = None

    if req.dataset_id:
        ds = _get_dataset_or_404(req.dataset_id, ctx.workspace.id, db)
        df = _load_active_df(ds)
        col_map = _get_col_map(ds)
        ds_id = ds.id
        ds_name = ds.name
        cache_key = f"{ds.id}:{ds.is_cleaned}:{ds.updated_at.isoformat() if ds.updated_at else ''}"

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
            title=question[:80],
        )
        db.add(conv)
        db.flush()

    return question, df, col_map, ds_name, cache_key, conv, history


@router.post("/chat")
async def chat_with_assistant(
    req: ChatRequest,
    ctx: AuthContext = Depends(get_current_context),
    db: Session = Depends(get_db),
):
    question, df, col_map, ds_name, cache_key, conv, history = _prepare_chat_context(req, ctx, db)

    result = await generate_assistant_response(
        question,
        df=df,
        col_map=col_map,
        history=history,
        dataset_name=ds_name,
        dataset_cache_key=cache_key,
        demo_mode=req.demo_mode,
    )

    db.add(AIMessage(conversation_id=conv.id, role="user", content=question))
    db.add(
        AIMessage(
            conversation_id=conv.id,
            role="assistant",
            content=result["answer"],
            metadata_json={
                "mode": result["mode"],
                "provider": result.get("provider"),
                "model": result.get("model"),
                "fallback_used": result.get("fallback_used", False),
                "demo_mode": result.get("demo_mode", False),
                "general_ai_available": result["general_ai_available"],
                "used_dataset_context": result["used_dataset_context"],
                "follow_up_questions": result["follow_up_questions"],
                "timings": result.get("timings"),
            },
        )
    )
    db.commit()

    return {
        "conversation_id": conv.id,
        "answer": result["answer"],
        "mode": result["mode"],
        "provider": result.get("provider"),
        "model": result.get("model"),
        "fallback_used": result.get("fallback_used", False),
        "demo_mode": result.get("demo_mode", False),
        "general_ai_available": result["general_ai_available"],
        "used_dataset_context": result["used_dataset_context"],
        "follow_up_questions": result["follow_up_questions"],
        "timings": result.get("timings"),
    }


@router.post("/chat/stream")
async def stream_chat_with_assistant(
    req: ChatRequest,
    ctx: AuthContext = Depends(get_current_context),
    db: Session = Depends(get_db),
):
    question, df, col_map, ds_name, cache_key, conv, history = _prepare_chat_context(req, ctx, db)
    db.commit()  # Commit conversation creation before streaming

    async def event_generator():
        final_data = None
        async for ev in stream_assistant_response(
            question,
            df=df,
            col_map=col_map,
            history=history,
            dataset_name=ds_name,
            dataset_cache_key=cache_key,
            demo_mode=req.demo_mode,
        ):
            if ev["event"] == "done":
                final_data = ev["data"]
                # Persist user + assistant messages
                db.add(AIMessage(conversation_id=conv.id, role="user", content=question))
                db.add(
                    AIMessage(
                        conversation_id=conv.id,
                        role="assistant",
                        content=final_data["full_text"],
                        metadata_json={
                            "mode": final_data["mode"],
                            "provider": final_data.get("provider"),
                            "model": final_data.get("model"),
                            "fallback_used": final_data.get("fallback_used", False),
                            "demo_mode": final_data.get("demo_mode", False),
                            "general_ai_available": final_data["general_ai_available"],
                            "used_dataset_context": final_data["used_dataset_context"],
                            "follow_up_questions": final_data["follow_up_questions"],
                            "timings": final_data.get("timings"),
                        },
                    )
                )
                db.commit()
                payload = {k: v for k, v in final_data.items() if k != "full_text"}
                payload["conversation_id"] = conv.id
                yield f"event: done\ndata: {json.dumps(payload)}\n\n"
            else:
                yield f"event: {ev['event']}\ndata: {json.dumps(ev['data'])}\n\n"

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )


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
