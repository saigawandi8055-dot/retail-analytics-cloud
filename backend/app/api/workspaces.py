from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.api.deps import AuthContext, get_current_context
from app.core.database import get_db
from app.models.db_models import ActivityLog, Notification, SavedAnalysis

router = APIRouter(prefix="/api/workspace", tags=["Workspace"])


@router.get("/notifications")
def list_notifications(
    ctx: AuthContext = Depends(get_current_context),
    db: Session = Depends(get_db),
):
    items = (
        db.query(Notification)
        .filter(Notification.workspace_id == ctx.workspace.id)
        .order_by(Notification.created_at.desc())
        .limit(50)
        .all()
    )
    return [
        {
            "id": n.id,
            "title": n.title,
            "message": n.message,
            "level": n.level,
            "is_read": n.is_read,
            "created_at": n.created_at.isoformat(),
        }
        for n in items
    ]


@router.post("/notifications/{notification_id}/read")
def mark_notification_read(
    notification_id: str,
    ctx: AuthContext = Depends(get_current_context),
    db: Session = Depends(get_db),
):
    n = (
        db.query(Notification)
        .filter(
            Notification.id == notification_id,
            Notification.workspace_id == ctx.workspace.id,
        )
        .first()
    )
    if not n:
        raise HTTPException(status_code=404, detail="Notification not found.")
    n.is_read = True
    db.commit()
    return {"status": "ok"}


@router.get("/history")
def get_analysis_history(
    ctx: AuthContext = Depends(get_current_context),
    db: Session = Depends(get_db),
):
    analyses = (
        db.query(SavedAnalysis)
        .filter(SavedAnalysis.workspace_id == ctx.workspace.id)
        .order_by(SavedAnalysis.created_at.desc())
        .limit(50)
        .all()
    )
    logs = (
        db.query(ActivityLog)
        .filter(ActivityLog.workspace_id == ctx.workspace.id)
        .order_by(ActivityLog.created_at.desc())
        .limit(50)
        .all()
    )
    return {
        "saved_analyses": [
            {
                "id": a.id,
                "dataset_id": a.dataset_id,
                "title": a.title,
                "analysis_type": a.analysis_type,
                "filters": a.filters_json,
                "results": a.results_json,
                "created_at": a.created_at.isoformat(),
            }
            for a in analyses
        ],
        "activity_logs": [
            {
                "id": l.id,
                "action": l.action,
                "details": l.details_json,
                "created_at": l.created_at.isoformat(),
            }
            for l in logs
        ],
    }
