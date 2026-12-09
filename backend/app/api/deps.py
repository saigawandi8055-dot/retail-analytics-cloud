from datetime import datetime, timezone
from typing import Optional
from fastapi import Depends, Header, HTTPException, status
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.core.security import decode_token
from app.models.db_models import Workspace, Profile


class AuthContext:
    def __init__(
        self,
        workspace: Workspace,
        user: Optional[Profile],
        is_guest: bool,
    ):
        self.workspace = workspace
        self.user = user
        self.is_guest = is_guest


def get_current_context(
    authorization: Optional[str] = Header(default=None),
    x_guest_token: Optional[str] = Header(default=None),
    db: Session = Depends(get_db),
) -> AuthContext:
    token: Optional[str] = None
    if authorization and authorization.lower().startswith("bearer "):
        token = authorization.split(" ", 1)[1].strip()
    elif x_guest_token:
        token = x_guest_token.strip()

    if not token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication or guest workspace token required.",
        )

    payload = decode_token(token)
    if not payload:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired session token.",
        )

    workspace_id = payload.get("workspace_id")
    is_guest = bool(payload.get("is_guest", False))
    subject = payload.get("sub")

    if not workspace_id:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token missing workspace context.",
        )

    workspace = db.query(Workspace).filter(Workspace.id == workspace_id).first()
    if not workspace:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Workspace not found or has expired.",
        )

    if workspace.is_guest and workspace.expires_at:
        expires_at = workspace.expires_at
        if expires_at.tzinfo is None:
            expires_at = expires_at.replace(tzinfo=timezone.utc)
        if expires_at < datetime.now(timezone.utc):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Guest workspace has expired. Please start a new session or register.",
            )

    # The signed token's guest claim must agree with the persisted workspace type.
    # Guest tokens are also bound to their own workspace subject.
    if is_guest != bool(workspace.is_guest):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Session type does not match this workspace.",
        )

    user: Optional[Profile] = None
    if is_guest:
        if subject != f"guest:{workspace.id}":
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Invalid guest workspace session.",
            )
    elif subject:
        user = db.query(Profile).filter(Profile.id == subject).first()
        if not user or workspace.owner_id != user.id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You do not have access to this workspace.",
            )
    else:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token missing user identity.",
        )

    return AuthContext(workspace=workspace, user=user, is_guest=workspace.is_guest)
