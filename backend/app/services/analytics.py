from typing import Any, Dict, List, Optional
import numpy as np
import pandas as pd


def _prepare_df(
    df: pd.DataFrame,
    col_map: Dict[str, str],
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
    category: Optional[str] = None,
    region: Optional[str] = None,
    product: Optional[str] = None,
) -> tuple[pd.DataFrame, Dict[str, str], List[str]]:
    """Return filtered DataFrame, reverse mapping (retail_field -> actual_col), and limitations."""
    rev = {v: k for k, v in col_map.items() if v and k in df.columns}
    work = df.copy()
    limitations: List[str] = []

    # Parse numeric fields safely
    for nf in ("sales", "profit", "quantity", "discount"):
        col = rev.get(nf)
        if col:
            work[col] = pd.to_numeric(
                work[col].astype(str).str.replace(",", "", regex=False).str.replace("$", "", regex=False),
                errors="coerce",
            )

    # Parse order_date safely
    date_col = rev.get("order_date")
    if date_col:
        work[date_col] = pd.to_datetime(work[date_col], errors="coerce", format="mixed")
        if start_date:
            work = work[work[date_col] >= pd.to_datetime(start_date)]
        if end_date:
            work = work[work[date_col] <= pd.to_datetime(end_date)]
    else:
        limitations.append("Order Date column is not mapped; time-series and growth metrics are unavailable.")

    cat_col = rev.get("category")
    if category and cat_col:
        work = work[work[cat_col].astype(str) == category]

    reg_col = rev.get("region")
    if region and reg_col:
        work = work[work[reg_col].astype(str) == region]

    prod_col = rev.get("product_name") or rev.get("product_id")
    if product and prod_col:
        work = work[work[prod_col].astype(str) == product]

    return work, rev, limitations


def compute_overview_kpis(
    df: pd.DataFrame,
    col_map: Dict[str, str],
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
    category: Optional[str] = None,
    region: Optional[str] = None,
) -> Dict[str, Any]:
    work, rev, limitations = _prepare_df(df, col_map, start_date, end_date, category, region)

    sales_col = rev.get("sales")
    profit_col = rev.get("profit")
    order_col = rev.get("order_id")
    cust_col = rev.get("customer_id") or rev.get("customer_name")
    qty_col = rev.get("quantity")
    date_col = rev.get("order_date")

    total_revenue = float(work[sales_col].sum()) if sales_col else None
    total_profit = float(work[profit_col].sum()) if profit_col else None
    profit_margin = (
        round((total_profit / total_revenue) * 100, 2)
        if total_revenue and total_profit is not None and total_revenue != 0
        else None
    )
    total_orders = int(work[order_col].nunique()) if order_col else int(len(work))
    avg_order_value = (
        round(total_revenue / total_orders, 2)
        if total_revenue is not None and total_orders > 0
        else None
    )
    total_customers = int(work[cust_col].nunique()) if cust_col else None
    units_sold = int(work[qty_col].sum()) if qty_col else None

    revenue_growth = None
    profit_growth = None
    if date_col and work[date_col].notna().any():
        valid_dates = work.dropna(subset=[date_col]).sort_values(date_col)
        if len(valid_dates) >= 2:
            mid = valid_dates[date_col].min() + (valid_dates[date_col].max() - valid_dates[date_col].min()) / 2
            first_half = valid_dates[valid_dates[date_col] <= mid]
            second_half = valid_dates[valid_dates[date_col] > mid]
            if sales_col and len(first_half) > 0 and len(second_half) > 0:
                r1 = float(first_half[sales_col].sum())
                r2 = float(second_half[sales_col].sum())
                if r1 != 0:
                    revenue_growth = round(((r2 - r1) / abs(r1)) * 100, 2)
            if profit_col and len(first_half) > 0 and len(second_half) > 0:
                p1 = float(first_half[profit_col].sum())
                p2 = float(second_half[profit_col].sum())
                if p1 != 0:
                    profit_growth = round(((p2 - p1) / abs(p1)) * 100, 2)

    if not sales_col:
        limitations.append("Sales/Revenue column is not mapped.")
    if not profit_col:
        limitations.append("Profit column is not mapped; profit & margin metrics are unavailable.")
    if not cust_col:
        limitations.append("Customer column is not mapped; customer count is unavailable.")

    # Filter options for UI
    filter_options = {
        "categories": sorted(df[rev["category"]].dropna().astype(str).unique().tolist())[:100]
        if "category" in rev
        else [],
        "regions": sorted(df[rev["region"]].dropna().astype(str).unique().tolist())[:100]
        if "region" in rev
        else [],
        "min_date": work[date_col].min().strftime("%Y-%m-%d") if date_col and work[date_col].notna().any() else None,
        "max_date": work[date_col].max().strftime("%Y-%m-%d") if date_col and work[date_col].notna().any() else None,
    }

    return {
        "kpis": {
            "total_revenue": round(total_revenue, 2) if total_revenue is not None else None,
            "total_profit": round(total_profit, 2) if total_profit is not None else None,
            "profit_margin": profit_margin,
            "total_orders": total_orders,
            "avg_order_value": avg_order_value,
            "total_customers": total_customers,
            "units_sold": units_sold,
            "revenue_growth_pct": revenue_growth,
            "profit_growth_pct": profit_growth,
        },
        "row_count": int(len(work)),
        "filter_options": filter_options,
        "limitations": limitations,
    }


def compute_sales_analytics(
    df: pd.DataFrame,
    col_map: Dict[str, str],
    granularity: str = "monthly",
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
    category: Optional[str] = None,
    region: Optional[str] = None,
) -> Dict[str, Any]:
    work, rev, limitations = _prepare_df(df, col_map, start_date, end_date, category, region)
    sales_col = rev.get("sales")
    profit_col = rev.get("profit")
    date_col = rev.get("order_date")
    cat_col = rev.get("category")
    sub_col = rev.get("sub_category")
    reg_col = rev.get("region")
    disc_col = rev.get("discount")

    trends: List[Dict[str, Any]] = []
    if date_col and sales_col:
        valid = work.dropna(subset=[date_col]).copy()
        if not valid.empty:
            freq_map = {"daily": "D", "monthly": "ME", "quarterly": "QE", "yearly": "YE"}
            freq = freq_map.get(granularity, "ME")
            fmt = "%Y-%m-%d" if granularity == "daily" else "%Y-%m"
            agg_dict: Dict[str, Any] = {sales_col: "sum"}
            if profit_col:
                agg_dict[profit_col] = "sum"
            grouped = valid.set_index(date_col).resample(freq).agg(agg_dict).reset_index()
            for _, row in grouped.iterrows():
                trends.append({
                    "period": row[date_col].strftime(fmt),
                    "revenue": round(float(row[sales_col]), 2),
                    "profit": round(float(row[profit_col]), 2) if profit_col else None,
                    "orders": int(len(valid[valid[date_col].dt.strftime(fmt) == row[date_col].strftime(fmt)])) if granularity != "daily" else None,
                })

    by_category = []
    if cat_col and sales_col:
        agg = {sales_col: "sum"}
        if profit_col:
            agg[profit_col] = "sum"
        g = work.groupby(cat_col, dropna=False).agg(agg).reset_index().sort_values(sales_col, ascending=False)
        for _, r in g.iterrows():
            by_category.append({
                "name": str(r[cat_col]),
                "revenue": round(float(r[sales_col]), 2),
                "profit": round(float(r[profit_col]), 2) if profit_col else None,
            })

    by_sub_category = []
    if sub_col and sales_col:
        agg = {sales_col: "sum"}
        if profit_col:
            agg[profit_col] = "sum"
        g = work.groupby(sub_col, dropna=False).agg(agg).reset_index().sort_values(sales_col, ascending=False).head(15)
        for _, r in g.iterrows():
            by_sub_category.append({
                "name": str(r[sub_col]),
                "revenue": round(float(r[sales_col]), 2),
                "profit": round(float(r[profit_col]), 2) if profit_col else None,
            })

    by_region = []
    if reg_col and sales_col:
        agg = {sales_col: "sum"}
        if profit_col:
            agg[profit_col] = "sum"
        g = work.groupby(reg_col, dropna=False).agg(agg).reset_index().sort_values(sales_col, ascending=False)
        for _, r in g.iterrows():
            by_region.append({
                "name": str(r[reg_col]),
                "revenue": round(float(r[sales_col]), 2),
                "profit": round(float(r[profit_col]), 2) if profit_col else None,
            })

    discount_analysis = []
    if disc_col and sales_col:
        d_series = pd.to_numeric(work[disc_col], errors="coerce").dropna()
        if not d_series.empty:
            bins = pd.cut(work[disc_col], bins=[-0.01, 0, 0.1, 0.2, 0.5, 1.0], labels=["0%", "1-10%", "11-20%", "21-50%", ">50%"])
            agg = {sales_col: "sum"}
            if profit_col:
                agg[profit_col] = "mean"
            dg = work.groupby(bins, observed=False).agg(agg).reset_index()
            for _, r in dg.iterrows():
                discount_analysis.append({
                    "bucket": str(r[disc_col]),
                    "revenue": round(float(r[sales_col]), 2) if pd.notna(r[sales_col]) else 0.0,
                    "avg_profit": round(float(r[profit_col]), 2) if profit_col and pd.notna(r[profit_col]) else None,
                })

    return {
        "granularity": granularity,
        "trends": trends,
        "by_category": by_category,
        "by_sub_category": by_sub_category,
        "by_region": by_region,
        "discount_analysis": discount_analysis,
        "limitations": limitations,
    }


def compute_product_analytics(
    df: pd.DataFrame,
    col_map: Dict[str, str],
    category: Optional[str] = None,
    region: Optional[str] = None,
    limit: int = 15,
) -> Dict[str, Any]:
    work, rev, limitations = _prepare_df(df, col_map, category=category, region=region)
    prod_col = rev.get("product_name") or rev.get("product_id")
    sales_col = rev.get("sales")
    profit_col = rev.get("profit")
    qty_col = rev.get("quantity")

    if not prod_col or not sales_col:
        limitations.append("Product Name/ID and Sales columns are required for product analytics.")
        return {"top_products": [], "bottom_products": [], "limitations": limitations}

    agg: Dict[str, Any] = {sales_col: "sum"}
    if profit_col:
        agg[profit_col] = "sum"
    if qty_col:
        agg[qty_col] = "sum"

    grouped = work.groupby(prod_col, dropna=False).agg(agg).reset_index()
    grouped = grouped.sort_values(sales_col, ascending=False)

    def _fmt(rows_df: pd.DataFrame) -> List[Dict[str, Any]]:
        out = []
        for _, r in rows_df.iterrows():
            rev_val = float(r[sales_col])
            prof_val = float(r[profit_col]) if profit_col else None
            out.append({
                "product": str(r[prod_col]),
                "revenue": round(rev_val, 2),
                "profit": round(prof_val, 2) if prof_val is not None else None,
                "margin_pct": round((prof_val / rev_val) * 100, 2) if prof_val is not None and rev_val != 0 else None,
                "units_sold": int(r[qty_col]) if qty_col else None,
            })
        return out

    top_products = _fmt(grouped.head(limit))
    bottom_products = _fmt(grouped.tail(limit).sort_values(sales_col, ascending=True))

    return {
        "top_products": top_products,
        "bottom_products": bottom_products,
        "total_unique_products": int(len(grouped)),
        "limitations": limitations,
    }


def compute_customer_analytics(
    df: pd.DataFrame,
    col_map: Dict[str, str],
    limit: int = 15,
) -> Dict[str, Any]:
    work, rev, limitations = _prepare_df(df, col_map)
    cust_col = rev.get("customer_id") or rev.get("customer_name")
    sales_col = rev.get("sales")
    order_col = rev.get("order_id")

    if not cust_col or not sales_col:
        limitations.append("Customer ID/Name and Sales columns are required for customer analytics.")
        return {"summary": {}, "top_customers": [], "limitations": limitations}

    agg: Dict[str, Any] = {sales_col: ["sum", "count"]}
    if order_col:
        agg[order_col] = "nunique"

    grouped = work.groupby(cust_col).agg({
        sales_col: "sum",
        **({order_col: "nunique"} if order_col else {sales_col: ["sum", "count"]}),
    })

    # Simpler explicit aggregation to avoid MultiIndex issues
    cust_rev = work.groupby(cust_col)[sales_col].sum()
    cust_orders = work.groupby(cust_col)[order_col].nunique() if order_col else work.groupby(cust_col)[sales_col].count()

    cdf = pd.DataFrame({
        "customer": cust_rev.index.astype(str),
        "revenue": cust_rev.values,
        "orders": cust_orders.values,
    }).sort_values("revenue", ascending=False)

    total_customers = int(len(cdf))
    repeat_customers = int((cdf["orders"] > 1).sum())
    avg_cust_val = round(float(cdf["revenue"].mean()), 2) if total_customers > 0 else 0.0
    avg_freq = round(float(cdf["orders"].mean()), 2) if total_customers > 0 else 0.0

    top_customers = [
        {
            "customer": r["customer"],
            "revenue": round(float(r["revenue"]), 2),
            "orders": int(r["orders"]),
        }
        for _, r in cdf.head(limit).iterrows()
    ]

    return {
        "summary": {
            "total_customers": total_customers,
            "repeat_customers": repeat_customers,
            "repeat_rate_pct": round((repeat_customers / total_customers) * 100, 2) if total_customers > 0 else 0.0,
            "avg_customer_value": avg_cust_val,
            "avg_purchase_frequency": avg_freq,
        },
        "top_customers": top_customers,
        "limitations": limitations,
    }


def compute_regional_analytics(
    df: pd.DataFrame,
    col_map: Dict[str, str],
) -> Dict[str, Any]:
    work, rev, limitations = _prepare_df(df, col_map)
    reg_col = rev.get("region")
    state_col = rev.get("state")
    city_col = rev.get("city")
    sales_col = rev.get("sales")
    profit_col = rev.get("profit")

    if not sales_col or not (reg_col or state_col or city_col):
        limitations.append("Sales and at least one geographic column (Region, State, City) are required.")
        return {"by_region": [], "by_state": [], "by_city": [], "limitations": limitations}

    def _geo(col_name: Optional[str], top_n: int = 20) -> List[Dict[str, Any]]:
        if not col_name:
            return []
        agg: Dict[str, Any] = {sales_col: "sum"}
        if profit_col:
            agg[profit_col] = "sum"
        g = work.groupby(col_name, dropna=False).agg(agg).reset_index().sort_values(sales_col, ascending=False).head(top_n)
        out = []
        for _, r in g.iterrows():
            rv = float(r[sales_col])
            pv = float(r[profit_col]) if profit_col else None
            out.append({
                "name": str(r[col_name]),
                "revenue": round(rv, 2),
                "profit": round(pv, 2) if pv is not None else None,
                "margin_pct": round((pv / rv) * 100, 2) if pv is not None and rv != 0 else None,
            })
        return out

    return {
        "by_region": _geo(reg_col, 25),
        "by_state": _geo(state_col, 25),
        "by_city": _geo(city_col, 25),
        "limitations": limitations,
    }
