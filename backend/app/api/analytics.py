from typing import Optional
from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.api.datasets import _get_col_map, _get_dataset_or_404, _load_active_df
from app.api.deps import AuthContext, get_current_context
from app.core.database import get_db
from app.models.db_models import SavedAnalysis
from app.services.analytics import (
    compute_customer_analytics,
    compute_overview_kpis,
    compute_product_analytics,
    compute_regional_analytics,
    compute_sales_analytics,
)

router = APIRouter(prefix="/api/analytics", tags=["Analytics"])


class SaveAnalysisRequest(BaseModel):
    dataset_id: str
    title: str
    analysis_type: str
    filters: dict = {}
    results: dict = {}


@router.get("/{dataset_id}/overview")
def get_overview(
    dataset_id: str,
    start_date: Optional[str] = Query(default=None),
    end_date: Optional[str] = Query(default=None),
    category: Optional[str] = Query(default=None),
    region: Optional[str] = Query(default=None),
    ctx: AuthContext = Depends(get_current_context),
    db: Session = Depends(get_db),
):
    ds = _get_dataset_or_404(dataset_id, ctx.workspace.id, db)
    df = _load_active_df(ds)
    col_map = _get_col_map(ds)
    return compute_overview_kpis(df, col_map, start_date, end_date, category, region)


@router.get("/{dataset_id}/sales")
def get_sales(
    dataset_id: str,
    granularity: str = Query("monthly", pattern="^(daily|monthly|quarterly|yearly)$"),
    start_date: Optional[str] = Query(default=None),
    end_date: Optional[str] = Query(default=None),
    category: Optional[str] = Query(default=None),
    region: Optional[str] = Query(default=None),
    ctx: AuthContext = Depends(get_current_context),
    db: Session = Depends(get_db),
):
    ds = _get_dataset_or_404(dataset_id, ctx.workspace.id, db)
    df = _load_active_df(ds)
    col_map = _get_col_map(ds)
    return compute_sales_analytics(df, col_map, granularity, start_date, end_date, category, region)


@router.get("/{dataset_id}/products")
def get_products(
    dataset_id: str,
    category: Optional[str] = Query(default=None),
    region: Optional[str] = Query(default=None),
    limit: int = Query(15, ge=5, le=50),
    ctx: AuthContext = Depends(get_current_context),
    db: Session = Depends(get_db),
):
    ds = _get_dataset_or_404(dataset_id, ctx.workspace.id, db)
    df = _load_active_df(ds)
    col_map = _get_col_map(ds)
    return compute_product_analytics(df, col_map, category, region, limit)


@router.get("/{dataset_id}/customers")
def get_customers(
    dataset_id: str,
    limit: int = Query(15, ge=5, le=50),
    ctx: AuthContext = Depends(get_current_context),
    db: Session = Depends(get_db),
):
    ds = _get_dataset_or_404(dataset_id, ctx.workspace.id, db)
    df = _load_active_df(ds)
    col_map = _get_col_map(ds)
    return compute_customer_analytics(df, col_map, limit)


@router.get("/{dataset_id}/regional")
def get_regional(
    dataset_id: str,
    ctx: AuthContext = Depends(get_current_context),
    db: Session = Depends(get_db),
):
    ds = _get_dataset_or_404(dataset_id, ctx.workspace.id, db)
    df = _load_active_df(ds)
    col_map = _get_col_map(ds)
    return compute_regional_analytics(df, col_map)


@router.post("/save")
def save_analysis(
    req: SaveAnalysisRequest,
    ctx: AuthContext = Depends(get_current_context),
    db: Session = Depends(get_db),
):
    _get_dataset_or_404(req.dataset_id, ctx.workspace.id, db)
    item = SavedAnalysis(
        workspace_id=ctx.workspace.id,
        dataset_id=req.dataset_id,
        title=req.title,
        analysis_type=req.analysis_type,
        filters_json=req.filters,
        results_json=req.results,
    )
    db.add(item)
    db.commit()
    return {"id": item.id, "title": item.title, "created_at": item.created_at.isoformat()}
