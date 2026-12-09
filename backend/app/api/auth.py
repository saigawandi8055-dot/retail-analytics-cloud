from datetime import datetime, timedelta, timezone
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, EmailStr, Field
from sqlalchemy.orm import Session
from app.core.config import settings
from app.core.database import get_db
from app.core.security import create_access_token, hash_password, verify_password
from app.models.db_models import ActivityLog, Dataset, Notification, Profile, Report, Workspace
from app.services.storage import delete_workspace_file
from app.api.deps import AuthContext, get_current_context

router = APIRouter(prefix="/api/auth", tags=["Authentication"])


class RegisterRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)
    full_name: str = Field(min_length=1, max_length=120)
    company_name: Optional[str] = Field(default=None, max_length=120)


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class PasswordResetRequest(BaseModel):
    email: EmailStr


class ProfileUpdateRequest(BaseModel):
    full_name: Optional[str] = Field(default=None, max_length=120)
    company_name: Optional[str] = Field(default=None, max_length=120)


@router.post("/guest")
def create_guest_session(db: Session = Depends(get_db)):
    expires_at = datetime.now(timezone.utc) + timedelta(hours=settings.GUEST_RETENTION_HOURS)
    workspace = Workspace(
        name="Guest Workspace",
        is_guest=True,
        expires_at=expires_at,
    )
    db.add(workspace)
    db.flush()

    db.add(
        Notification(
            workspace_id=workspace.id,
            title="Guest Workspace Active",
            message=f"Explore Retail Analytics Cloud freely. Guest data expires in {settings.GUEST_RETENTION_HOURS} hours.",
            level="info",
        )
    )
    db.add(
        ActivityLog(
            workspace_id=workspace.id,
            action="guest_session_created",
            details_json={"expires_at": expires_at.isoformat()},
        )
    )
    db.commit()

    token = create_access_token(
        subject=f"guest:{workspace.id}",
        workspace_id=workspace.id,
        is_guest=True,
    )
    return {
        "access_token": token,
        "token_type": "bearer",
        "is_guest": True,
        "workspace": {
            "id": workspace.id,
            "name": workspace.name,
            "is_guest": True,
            "expires_at": expires_at.isoformat(),
        },
        "limits": {
            "max_file_size_mb": settings.GUEST_MAX_FILE_SIZE_MB,
            "max_rows": settings.GUEST_MAX_ROWS,
            "max_datasets": settings.GUEST_MAX_DATASETS,
            "retention_hours": settings.GUEST_RETENTION_HOURS,
        },
    }


@router.post("/register", status_code=status.HTTP_201_CREATED)
def register(req: RegisterRequest, db: Session = Depends(get_db)):
    existing = db.query(Profile).filter(Profile.email == req.email.lower()).first()
    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email already exists.",
        )

    user = Profile(
        email=req.email.lower(),
        full_name=req.full_name.strip(),
        company_name=req.company_name.strip() if req.company_name else None,
        password_hash=hash_password(req.password),
    )
    db.add(user)
    db.flush()

    workspace = Workspace(
        name=f"{user.full_name}'s Workspace",
        owner_id=user.id,
        is_guest=False,
    )
    db.add(workspace)
    db.flush()

    db.add(
        Notification(
            workspace_id=workspace.id,
            title="Welcome to Retail Analytics Cloud",
            message="Your private workspace is ready. Upload a retail dataset to begin.",
            level="success",
        )
    )
    db.add(
        ActivityLog(
            workspace_id=workspace.id,
            action="user_registered",
            details_json={"email": user.email},
        )
    )
    db.commit()

    token = create_access_token(
        subject=user.id,
        workspace_id=workspace.id,
        is_guest=False,
    )
    return {
        "access_token": token,
        "token_type": "bearer",
        "is_guest": False,
        "user": {
            "id": user.id,
            "email": user.email,
            "full_name": user.full_name,
            "company_name": user.company_name,
        },
        "workspace": {
            "id": workspace.id,
            "name": workspace.name,
            "is_guest": False,
        },
    }


@router.post("/login")
def login(req: LoginRequest, db: Session = Depends(get_db)):
    user = db.query(Profile).filter(Profile.email == req.email.lower()).first()
    if not user or not user.password_hash or not verify_password(req.password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password.",
        )

    workspace = db.query(Workspace).filter(Workspace.owner_id == user.id, Workspace.is_guest == False).first()
    if not workspace:
        workspace = Workspace(name=f"{user.full_name or 'My'}'s Workspace", owner_id=user.id, is_guest=False)
        db.add(workspace)
        db.flush()

    db.add(
        ActivityLog(
            workspace_id=workspace.id,
            action="user_login",
            details_json={"email": user.email},
        )
    )
    db.commit()

    token = create_access_token(
        subject=user.id,
        workspace_id=workspace.id,
        is_guest=False,
    )
    return {
        "access_token": token,
        "token_type": "bearer",
        "is_guest": False,
        "user": {
            "id": user.id,
            "email": user.email,
            "full_name": user.full_name,
            "company_name": user.company_name,
        },
        "workspace": {
            "id": workspace.id,
            "name": workspace.name,
            "is_guest": False,
        },
    }


@router.post("/forgot-password")
def forgot_password(req: PasswordResetRequest):
    # Do not claim an email was sent: no mail/reset-token provider is configured.
    raise HTTPException(
        status_code=status.HTTP_501_NOT_IMPLEMENTED,
        detail="Password reset is not configured yet. Contact the application administrator.",
    )


@router.get("/me")
def get_me(ctx: AuthContext = Depends(get_current_context)):
    limits = (
        {
            "max_file_size_mb": settings.GUEST_MAX_FILE_SIZE_MB,
            "max_rows": settings.GUEST_MAX_ROWS,
            "max_datasets": settings.GUEST_MAX_DATASETS,
            "retention_hours": settings.GUEST_RETENTION_HOURS,
        }
        if ctx.is_guest
        else {
            "max_file_size_mb": settings.REGISTERED_MAX_FILE_SIZE_MB,
            "max_rows": settings.REGISTERED_MAX_ROWS,
            "max_datasets": settings.REGISTERED_MAX_DATASETS,
            "retention_hours": None,
        }
    )
    return {
        "is_guest": ctx.is_guest,
        "user": {
            "id": ctx.user.id,
            "email": ctx.user.email,
            "full_name": ctx.user.full_name,
            "company_name": ctx.user.company_name,
        }
        if ctx.user
        else None,
        "workspace": {
            "id": ctx.workspace.id,
            "name": ctx.workspace.name,
            "is_guest": ctx.workspace.is_guest,
            "expires_at": ctx.workspace.expires_at.isoformat() if ctx.workspace.expires_at else None,
        },
        "limits": limits,
    }


@router.patch("/me")
def update_me(
    req: ProfileUpdateRequest,
    ctx: AuthContext = Depends(get_current_context),
    db: Session = Depends(get_db),
):
    if ctx.is_guest or not ctx.user:
        raise HTTPException(status_code=403, detail="Guest users cannot update profile details.")
    if req.full_name is not None:
        ctx.user.full_name = req.full_name.strip()
    if req.company_name is not None:
        ctx.user.company_name = req.company_name.strip()
    db.commit()
    return {
        "id": ctx.user.id,
        "email": ctx.user.email,
        "full_name": ctx.user.full_name,
        "company_name": ctx.user.company_name,
    }


def _delete_workspace_storage(workspace_id: str, db: Session) -> None:
    datasets = db.query(Dataset).filter(Dataset.workspace_id == workspace_id).all()
    reports = db.query(Report).filter(Report.workspace_id == workspace_id).all()
    paths = set()
    for dataset in datasets:
        if dataset.original_storage_path:
            paths.add(dataset.original_storage_path)
        if dataset.cleaned_storage_path:
            paths.add(dataset.cleaned_storage_path)
    for report in reports:
        if report.storage_path:
            paths.add(report.storage_path)
    # Delete remote files before database rows; if storage fails, keep the account
    # intact so the user can retry instead of silently orphaning their data.
    for path in paths:
        delete_workspace_file(path)


@router.delete("/account")
def delete_account(
    ctx: AuthContext = Depends(get_current_context),
    db: Session = Depends(get_db),
):
    if ctx.is_guest or not ctx.user:
        _delete_workspace_storage(ctx.workspace.id, db)
        db.delete(ctx.workspace)
        db.commit()
        return {"message": "Guest workspace and stored files deleted."}

    workspaces = db.query(Workspace).filter(Workspace.owner_id == ctx.user.id).all()
    for workspace in workspaces:
        _delete_workspace_storage(workspace.id, db)
    db.delete(ctx.user)
    db.commit()
    return {"message": "Account, associated workspaces, and stored files permanently deleted."}
