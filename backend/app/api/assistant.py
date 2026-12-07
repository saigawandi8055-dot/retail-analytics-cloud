from typing import Optional
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.api.datasets import _get_col_map, _get_dataset_or_404, _load_active_df
from app.api.deps import AuthContext, get_current_context
from app.core.database import get_db
from app.models.db_models import AIConversation, AIMessage
from app.services.ai_assistant import generate_assistant_response

router = APIRouter(prefix="/api/assistant", tags=["AI Assistant"])


class ChatRequest(BaseModel):
    dataset_id: str
    question: str = Field(min_length=2, max_length=1000)
    conversation_id: Optional[str] = None


@router.post("/chat")
async def chat_with_assistant(
    req: ChatRequest,
    ctx: AuthContext = Depends(get_current_context),
    db: Session = Depends(get_db),
):
    ds = _get_dataset_or_404(req.dataset_id, ctx.workspace.id, db)
    df = _load_active_df(ds)
    col_map = _get_col_map(ds)

    conv: Optional[AIConversation] = None
    if req.conversation_id:
        conv = (
            db.query(AIConversation)
            .filter(
                AIConversation.id == req.conversation_id,
                AIConversation.workspace_id == ctx.workspace.id,
            )
            .first()
        )
    if not conv:
        conv = AIConversation(
            workspace_id=ctx.workspace.id,
            dataset_id=ds.id,
            title=req.question[:80],
        )
        db.add(conv)
        db.flush()

    db.add(AIMessage(conversation_id=conv.id, role="user", content=req.question))

    result = await generate_assistant_response(req.question, df, col_map)

    db.add(
        AIMessage(
            conversation_id=conv.id,
            role="assistant",
            content=result["answer"],
            metadata_json={"mode": result["mode"], "follow_up_questions": result["follow_up_questions"]},
        )
    )
    db.commit()

    return {
        "conversation_id": conv.id,
        "answer": result["answer"],
        "mode": result["mode"],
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
