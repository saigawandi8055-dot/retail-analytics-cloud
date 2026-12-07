from pathlib import Path
from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import Response
from sqlalchemy.orm import Session

from app.api.datasets import _get_col_map, _get_dataset_or_404, _load_active_df
from app.api.deps import AuthContext, get_current_context
from app.core.database import get_db
from app.models.db_models import ActivityLog, Report
from app.services.reports import generate_csv_export, generate_excel_report, generate_pdf_report
from app.services.storage import save_workspace_file

router = APIRouter(prefix="/api/reports", tags=["Reports"])


@router.post("/{dataset_id}/generate")
def generate_report(
    dataset_id: str,
    report_format: str = Query("pdf", pattern="^(pdf|xlsx|csv)$"),
    ctx: AuthContext = Depends(get_current_context),
    db: Session = Depends(get_db),
):
    ds = _get_dataset_or_404(dataset_id, ctx.workspace.id, db)
    df = _load_active_df(ds)
    col_map = _get_col_map(ds)

    if report_format == "pdf":
        content = generate_pdf_report(df, col_map, ds.name, ds.quality_score)
        media_type = "application/pdf"
    elif report_format == "xlsx":
        content = generate_excel_report(df, col_map, ds.name)
        media_type = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    else:
        content = generate_csv_export(df)
        media_type = "text/csv"

    rep = Report(
        workspace_id=ctx.workspace.id,
        dataset_id=ds.id,
        title=f"{ds.name} ({report_format.upper()} Report)",
        report_format=report_format,
        storage_path="",
    )
    db.add(rep)
    db.flush()

    saved_path = save_workspace_file(ctx.workspace.id, f"report_{rep.id}.{report_format}", content)
    rep.storage_path = saved_path
    db.add(
        ActivityLog(
            workspace_id=ctx.workspace.id,
            action="report_generated",
            details_json={"report_id": rep.id, "format": report_format, "dataset_id": ds.id},
        )
    )
    db.commit()

    return Response(
        content=content,
        media_type=media_type,
        headers={"Content-Disposition": f'attachment; filename="{ds.name}_report.{report_format}"'},
    )


@router.get("")
def list_reports(
    ctx: AuthContext = Depends(get_current_context),
    db: Session = Depends(get_db),
):
    reports = (
        db.query(Report)
        .filter(Report.workspace_id == ctx.workspace.id)
        .order_by(Report.created_at.desc())
        .limit(50)
        .all()
    )
    return [
        {
            "id": r.id,
            "dataset_id": r.dataset_id,
            "title": r.title,
            "report_format": r.report_format,
            "created_at": r.created_at.isoformat(),
        }
        for r in reports
    ]


@router.get("/{report_id}/download")
def download_saved_report(
    report_id: str,
    ctx: AuthContext = Depends(get_current_context),
    db: Session = Depends(get_db),
):
    rep = (
        db.query(Report)
        .filter(Report.id == report_id, Report.workspace_id == ctx.workspace.id)
        .first()
    )
    if not rep or not Path(rep.storage_path).exists():
        raise HTTPException(status_code=404, detail="Report file not found.")
    content = Path(rep.storage_path).read_bytes()
    media_types = {
        "pdf": "application/pdf",
        "xlsx": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        "csv": "text/csv",
    }
    return Response(
        content=content,
        media_type=media_types.get(rep.report_format, "application/octet-stream"),
        headers={"Content-Disposition": f'attachment; filename="report_{rep.id}.{rep.report_format}"'},
    )
