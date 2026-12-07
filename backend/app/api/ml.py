from typing import Optional
from fastapi import APIRouter, Depends, Query
from fastapi.responses import Response
import pandas as pd
from sqlalchemy.orm import Session

from app.api.datasets import _get_col_map, _get_dataset_or_404, _load_active_df
from app.api.deps import AuthContext, get_current_context
from app.core.database import get_db
from app.models.db_models import ActivityLog, CustomerSegment, Forecast
from app.services.forecasting import run_sales_forecasting
from app.services.reports import generate_csv_export
from app.services.segmentation import run_customer_segmentation

router = APIRouter(prefix="/api/ml", tags=["Machine Learning"])


@router.post("/{dataset_id}/segmentation")
def segment_customers(
    dataset_id: str,
    n_clusters: Optional[int] = Query(default=None, ge=2, le=6),
    ctx: AuthContext = Depends(get_current_context),
    db: Session = Depends(get_db),
):
    ds = _get_dataset_or_404(dataset_id, ctx.workspace.id, db)
    df = _load_active_df(ds)
    col_map = _get_col_map(ds)
    result = run_customer_segmentation(df, col_map, n_clusters)

    if result.get("supported"):
        db.add(
            CustomerSegment(
                workspace_id=ctx.workspace.id,
                dataset_id=ds.id,
                num_clusters=result["num_clusters"],
                silhouette_score=result["silhouette_score"],
                segments_summary_json=result["segments"],
            )
        )
        db.add(
            ActivityLog(
                workspace_id=ctx.workspace.id,
                action="segmentation_run",
                details_json={"dataset_id": ds.id, "clusters": result["num_clusters"]},
            )
        )
        db.commit()

    return result


@router.get("/{dataset_id}/segmentation/export")
def export_segmentation(
    dataset_id: str,
    n_clusters: Optional[int] = Query(default=None, ge=2, le=6),
    ctx: AuthContext = Depends(get_current_context),
    db: Session = Depends(get_db),
):
    ds = _get_dataset_or_404(dataset_id, ctx.workspace.id, db)
    df = _load_active_df(ds)
    col_map = _get_col_map(ds)
    result = run_customer_segmentation(df, col_map, n_clusters)
    if not result.get("supported"):
        return result
    csv_bytes = generate_csv_export(pd.DataFrame(result["customers"]))
    return Response(
        content=csv_bytes,
        media_type="text/csv",
        headers={"Content-Disposition": f'attachment; filename="{ds.name}_segments.csv"'},
    )


@router.post("/{dataset_id}/forecast")
def forecast_sales(
    dataset_id: str,
    horizon_days: int = Query(default=30, ge=7, le=180),
    granularity: str = Query(default="daily", pattern="^(daily|monthly)$"),
    ctx: AuthContext = Depends(get_current_context),
    db: Session = Depends(get_db),
):
    ds = _get_dataset_or_404(dataset_id, ctx.workspace.id, db)
    df = _load_active_df(ds)
    col_map = _get_col_map(ds)
    result = run_sales_forecasting(df, col_map, horizon_days, granularity)

    if result.get("supported"):
        db.add(
            Forecast(
                workspace_id=ctx.workspace.id,
                dataset_id=ds.id,
                model_name=result["best_model"],
                horizon_days=result["horizon_days"],
                granularity=result["granularity"],
                metrics_json={"models": result["models_comparison"]},
                forecast_data_json=result["series"],
            )
        )
        db.add(
            ActivityLog(
                workspace_id=ctx.workspace.id,
                action="forecast_run",
                details_json={"dataset_id": ds.id, "model": result["best_model"], "horizon_days": result["horizon_days"]},
            )
        )
        db.commit()

    return result


@router.get("/history")
def get_ml_history(
    ctx: AuthContext = Depends(get_current_context),
    db: Session = Depends(get_db),
):
    forecasts = (
        db.query(Forecast)
        .filter(Forecast.workspace_id == ctx.workspace.id)
        .order_by(Forecast.created_at.desc())
        .limit(25)
        .all()
    )
    segments = (
        db.query(CustomerSegment)
        .filter(CustomerSegment.workspace_id == ctx.workspace.id)
        .order_by(CustomerSegment.created_at.desc())
        .limit(25)
        .all()
    )
    return {
        "forecasts": [
            {
                "id": f.id,
                "dataset_id": f.dataset_id,
                "model_name": f.model_name,
                "horizon_days": f.horizon_days,
                "granularity": f.granularity,
                "metrics": f.metrics_json,
                "created_at": f.created_at.isoformat(),
            }
            for f in forecasts
        ],
        "segmentations": [
            {
                "id": s.id,
                "dataset_id": s.dataset_id,
                "num_clusters": s.num_clusters,
                "silhouette_score": s.silhouette_score,
                "segments": s.segments_summary_json,
                "created_at": s.created_at.isoformat(),
            }
            for s in segments
        ],
    }
