import io
from typing import Dict, List, Optional
import pandas as pd
from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile, status
from fastapi.responses import Response
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.api.deps import AuthContext, get_current_context
from app.core.config import settings
from app.core.database import get_db
from app.models.db_models import ActivityLog, CleaningOperation, Dataset, DatasetColumn, Notification
from app.services.cleaning import apply_cleaning_operations
from app.services.ingestion import profile_columns, read_dataframe_from_bytes, read_dataframe_from_path
from app.services.mapping import infer_column_mapping
from app.services.quality import analyze_data_quality
from app.services.reports import generate_csv_export
from app.services.storage import (
    compute_sha256,
    delete_workspace_file,
    save_workspace_file,
    validate_magic_bytes,
)

router = APIRouter(prefix="/api/datasets", tags=["Datasets"])


def _get_dataset_or_404(dataset_id: str, workspace_id: str, db: Session) -> Dataset:
    ds = (
        db.query(Dataset)
        .filter(Dataset.id == dataset_id, Dataset.workspace_id == workspace_id)
        .first()
    )
    if not ds:
        raise HTTPException(status_code=404, detail="Dataset not found in your workspace.")
    return ds


def _load_active_df(ds: Dataset) -> pd.DataFrame:
    path = ds.cleaned_storage_path if (ds.is_cleaned and ds.cleaned_storage_path) else ds.original_storage_path
    return read_dataframe_from_path(path, ds.file_format)


def _get_col_map(ds: Dataset) -> Dict[str, str]:
    return {
        c.column_name: c.mapped_field
        for c in ds.columns
        if c.mapped_field and c.is_confirmed
    }


class ColumnMappingUpdate(BaseModel):
    mappings: Dict[str, Optional[str]]


class CleanRequest(BaseModel):
    operations: List[str]
    preview_only: bool = False


@router.get("")
def list_datasets(
    ctx: AuthContext = Depends(get_current_context),
    db: Session = Depends(get_db),
):
    datasets = (
        db.query(Dataset)
        .filter(Dataset.workspace_id == ctx.workspace.id)
        .order_by(Dataset.created_at.desc())
        .all()
    )
    return [
        {
            "id": d.id,
            "name": d.name,
            "original_filename": d.original_filename,
            "file_format": d.file_format,
            "file_size_bytes": d.file_size_bytes,
            "row_count": d.row_count,
            "column_count": d.column_count,
            "quality_score": d.quality_score,
            "is_cleaned": d.is_cleaned,
            "status": d.status,
            "created_at": d.created_at.isoformat(),
        }
        for d in datasets
    ]


@router.post("/upload", status_code=status.HTTP_201_CREATED)
async def upload_dataset(
    file: UploadFile = File(...),
    ctx: AuthContext = Depends(get_current_context),
    db: Session = Depends(get_db),
):
    # Check dataset count limit
    current_count = db.query(Dataset).filter(Dataset.workspace_id == ctx.workspace.id).count()
    max_datasets = settings.GUEST_MAX_DATASETS if ctx.is_guest else settings.REGISTERED_MAX_DATASETS
    if current_count >= max_datasets:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=f"Dataset limit reached ({max_datasets} datasets). Delete an existing dataset or upgrade.",
        )

    max_mb = settings.GUEST_MAX_FILE_SIZE_MB if ctx.is_guest else settings.REGISTERED_MAX_FILE_SIZE_MB
    max_bytes = max_mb * 1024 * 1024
    chunks: list[bytes] = []
    total_bytes = 0
    while chunk := await file.read(1024 * 1024):
        total_bytes += len(chunk)
        if total_bytes > max_bytes:
            raise HTTPException(
                status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
                detail=f"File exceeds {max_mb} MB limit.",
            )
        chunks.append(chunk)
    raw_bytes = b"".join(chunks)

    filename = file.filename or "dataset.csv"
    file_format = validate_magic_bytes(filename, raw_bytes)
    sha256 = compute_sha256(raw_bytes)

    # Check duplicate hash in workspace
    dup_ds = (
        db.query(Dataset)
        .filter(Dataset.workspace_id == ctx.workspace.id, Dataset.file_sha256 == sha256)
        .first()
    )

    df = read_dataframe_from_bytes(raw_bytes, file_format)
    max_rows = settings.GUEST_MAX_ROWS if ctx.is_guest else settings.REGISTERED_MAX_ROWS
    if len(df) > max_rows:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Dataset has {len(df):,} rows, exceeding the {max_rows:,} row limit.",
        )

    ds_name = filename.rsplit(".", 1)[0]
    ds = Dataset(
        workspace_id=ctx.workspace.id,
        name=ds_name,
        original_filename=filename,
        file_format=file_format,
        file_size_bytes=len(raw_bytes),
        row_count=len(df),
        column_count=len(df.columns),
        original_storage_path="",
        file_sha256=sha256,
        status="uploaded",
    )
    db.add(ds)
    db.flush()

    saved_path = save_workspace_file(ctx.workspace.id, f"{ds.id}_original.{file_format}", raw_bytes)
    ds.original_storage_path = saved_path

    # Profile columns & infer mappings
    col_profiles = profile_columns(df)
    confirmed_map: Dict[str, str] = {}
    for cp in col_profiles:
        mapped_field, confidence, auto_confirmed = infer_column_mapping(
            cp["column_name"], cp["detected_dtype"]
        )
        if auto_confirmed and mapped_field:
            confirmed_map[cp["column_name"]] = mapped_field
        db.add(
            DatasetColumn(
                dataset_id=ds.id,
                column_name=cp["column_name"],
                detected_dtype=cp["detected_dtype"],
                mapped_field=mapped_field,
                mapping_confidence=confidence,
                is_confirmed=auto_confirmed,
                null_count=cp["null_count"],
                unique_count=cp["unique_count"],
                sample_values_json=cp["sample_values"],
            )
        )

    quality = analyze_data_quality(df, confirmed_map)
    ds.quality_score = quality["quality_score"]
    if confirmed_map:
        ds.status = "mapped"

    db.add(
        Notification(
            workspace_id=ctx.workspace.id,
            title="Dataset Uploaded",
            message=f"'{filename}' ({len(df):,} rows, {len(df.columns)} columns) processed. Quality score: {quality['quality_score']}/100.",
            level="success",
        )
    )
    db.add(
        ActivityLog(
            workspace_id=ctx.workspace.id,
            action="dataset_uploaded",
            details_json={"dataset_id": ds.id, "filename": filename, "rows": len(df)},
        )
    )
    db.commit()

    return {
        "id": ds.id,
        "name": ds.name,
        "row_count": ds.row_count,
        "column_count": ds.column_count,
        "quality_score": ds.quality_score,
        "duplicate_warning": f"Identical file already exists as '{dup_ds.name}'." if dup_ds else None,
    }


@router.get("/{dataset_id}")
def get_dataset_details(
    dataset_id: str,
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=200),
    ctx: AuthContext = Depends(get_current_context),
    db: Session = Depends(get_db),
):
    ds = _get_dataset_or_404(dataset_id, ctx.workspace.id, db)
    df = _load_active_df(ds)

    start = (page - 1) * page_size
    end = start + page_size
    preview_df = df.iloc[start:end].fillna("")
    rows = preview_df.to_dict(orient="records")

    return {
        "dataset": {
            "id": ds.id,
            "name": ds.name,
            "original_filename": ds.original_filename,
            "file_format": ds.file_format,
            "file_size_bytes": ds.file_size_bytes,
            "row_count": len(df),
            "column_count": len(df.columns),
            "quality_score": ds.quality_score,
            "is_cleaned": ds.is_cleaned,
            "status": ds.status,
            "created_at": ds.created_at.isoformat(),
        },
        "columns": [
            {
                "id": c.id,
                "column_name": c.column_name,
                "detected_dtype": c.detected_dtype,
                "mapped_field": c.mapped_field,
                "mapping_confidence": c.mapping_confidence,
                "is_confirmed": c.is_confirmed,
                "null_count": c.null_count,
                "unique_count": c.unique_count,
                "sample_values": c.sample_values_json,
            }
            for c in ds.columns
        ],
        "preview": {
            "page": page,
            "page_size": page_size,
            "total_rows": len(df),
            "columns": list(df.columns),
            "rows": rows,
        },
    }


@router.put("/{dataset_id}/mapping")
def update_column_mapping(
    dataset_id: str,
    req: ColumnMappingUpdate,
    ctx: AuthContext = Depends(get_current_context),
    db: Session = Depends(get_db),
):
    ds = _get_dataset_or_404(dataset_id, ctx.workspace.id, db)
    for col in ds.columns:
        if col.column_name in req.mappings:
            new_field = req.mappings[col.column_name]
            col.mapped_field = new_field if new_field else None
            col.is_confirmed = bool(new_field)
            if new_field:
                col.mapping_confidence = 1.0
    ds.status = "mapped"
    db.flush()

    df = _load_active_df(ds)
    quality = analyze_data_quality(df, _get_col_map(ds))
    ds.quality_score = quality["quality_score"]
    db.commit()
    return {"status": "ok", "quality_score": ds.quality_score}


@router.get("/{dataset_id}/quality")
def get_dataset_quality(
    dataset_id: str,
    ctx: AuthContext = Depends(get_current_context),
    db: Session = Depends(get_db),
):
    ds = _get_dataset_or_404(dataset_id, ctx.workspace.id, db)
    df = _load_active_df(ds)
    quality = analyze_data_quality(df, _get_col_map(ds))
    history = (
        db.query(CleaningOperation)
        .filter(CleaningOperation.dataset_id == ds.id, CleaningOperation.is_reverted == False)
        .order_by(CleaningOperation.created_at.desc())
        .all()
    )
    return {
        **quality,
        "is_cleaned": ds.is_cleaned,
        "cleaning_history": [
            {
                "id": h.id,
                "operation_type": h.operation_type,
                "rows_affected": h.rows_affected,
                "created_at": h.created_at.isoformat(),
            }
            for h in history
        ],
    }


@router.post("/{dataset_id}/clean")
def clean_dataset(
    dataset_id: str,
    req: CleanRequest,
    ctx: AuthContext = Depends(get_current_context),
    db: Session = Depends(get_db),
):
    ds = _get_dataset_or_404(dataset_id, ctx.workspace.id, db)
    df = _load_active_df(ds)
    col_map = _get_col_map(ds)

    cleaned_df, total_affected, details = apply_cleaning_operations(df, req.operations, col_map)
    new_quality = analyze_data_quality(cleaned_df, col_map)

    if req.preview_only:
        return {
            "preview": True,
            "rows_before": len(df),
            "rows_after": len(cleaned_df),
            "total_affected": total_affected,
            "details": details,
            "projected_quality_score": new_quality["quality_score"],
        }

    # Save cleaned CSV snapshot
    csv_bytes = cleaned_df.to_csv(index=False).encode("utf-8")
    cleaned_path = save_workspace_file(ctx.workspace.id, f"{ds.id}_cleaned.csv", csv_bytes)
    ds.cleaned_storage_path = cleaned_path
    ds.is_cleaned = True
    ds.status = "cleaned"
    ds.row_count = len(cleaned_df)
    ds.quality_score = new_quality["quality_score"]

    op_record = CleaningOperation(
        dataset_id=ds.id,
        workspace_id=ctx.workspace.id,
        operation_type=",".join(req.operations),
        parameters_json={"operations": req.operations, "details": details},
        rows_affected=total_affected,
        snapshot_path=cleaned_path,
    )
    db.add(op_record)
    db.add(
        ActivityLog(
            workspace_id=ctx.workspace.id,
            action="dataset_cleaned",
            details_json={"dataset_id": ds.id, "operations": req.operations, "rows_affected": total_affected},
        )
    )
    db.commit()

    return {
        "preview": False,
        "rows_before": len(df),
        "rows_after": len(cleaned_df),
        "total_affected": total_affected,
        "quality_score": ds.quality_score,
        "details": details,
    }


@router.post("/{dataset_id}/restore")
def restore_original_dataset(
    dataset_id: str,
    ctx: AuthContext = Depends(get_current_context),
    db: Session = Depends(get_db),
):
    ds = _get_dataset_or_404(dataset_id, ctx.workspace.id, db)
    if ds.cleaned_storage_path:
        delete_workspace_file(ds.cleaned_storage_path)
    ds.cleaned_storage_path = None
    ds.is_cleaned = False
    ds.status = "mapped"

    orig_df = read_dataframe_from_path(ds.original_storage_path, ds.file_format)
    ds.row_count = len(orig_df)
    quality = analyze_data_quality(orig_df, _get_col_map(ds))
    ds.quality_score = quality["quality_score"]

    db.query(CleaningOperation).filter(CleaningOperation.dataset_id == ds.id).update({"is_reverted": True})
    db.commit()
    return {"status": "restored", "row_count": ds.row_count, "quality_score": ds.quality_score}


@router.get("/{dataset_id}/download")
def download_dataset(
    dataset_id: str,
    version: str = Query("active", pattern="^(active|original)$"),
    ctx: AuthContext = Depends(get_current_context),
    db: Session = Depends(get_db),
):
    ds = _get_dataset_or_404(dataset_id, ctx.workspace.id, db)
    if version == "original":
        df = read_dataframe_from_path(ds.original_storage_path, ds.file_format)
    else:
        df = _load_active_df(ds)
    csv_bytes = generate_csv_export(df)
    filename = f"{ds.name}_{version}.csv"
    return Response(
        content=csv_bytes,
        media_type="text/csv",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@router.delete("/{dataset_id}")
def delete_dataset(
    dataset_id: str,
    ctx: AuthContext = Depends(get_current_context),
    db: Session = Depends(get_db),
):
    ds = _get_dataset_or_404(dataset_id, ctx.workspace.id, db)
    delete_workspace_file(ds.original_storage_path)
    if ds.cleaned_storage_path:
        delete_workspace_file(ds.cleaned_storage_path)
    db.delete(ds)
    db.commit()
    return {"status": "deleted"}
