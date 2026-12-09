import io
from datetime import datetime, timezone
from typing import Any, Dict, Optional
import pandas as pd
from xml.sax.saxutils import escape
from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from app.services.analytics import (
    compute_customer_analytics,
    compute_overview_kpis,
    compute_product_analytics,
    compute_regional_analytics,
    compute_sales_analytics,
)
from app.services.storage import sanitize_csv_cell


def generate_csv_export(df: pd.DataFrame) -> bytes:
    safe_df = df.copy()
    for col in safe_df.select_dtypes(include=["object", "string"]).columns:
        safe_df[col] = safe_df[col].apply(sanitize_csv_cell)
    return safe_df.to_csv(index=False).encode("utf-8")


def generate_excel_report(
    df: pd.DataFrame,
    col_map: Dict[str, str],
    dataset_name: str,
) -> bytes:
    overview = compute_overview_kpis(df, col_map)
    sales = compute_sales_analytics(df, col_map)
    products = compute_product_analytics(df, col_map)
    customers = compute_customer_analytics(df, col_map)
    regional = compute_regional_analytics(df, col_map)

    buf = io.BytesIO()
    with pd.ExcelWriter(buf, engine="openpyxl") as writer:
        # Sheet 1: Executive KPIs
        kpi_rows = [{"Metric": k, "Value": v} for k, v in overview["kpis"].items()]
        pd.DataFrame(kpi_rows).to_excel(writer, sheet_name="Executive_KPIs", index=False)

        # Sheet 2: Sales Trends
        if sales["trends"]:
            pd.DataFrame(sales["trends"]).to_excel(writer, sheet_name="Sales_Trends", index=False)

        # Sheet 3: Category & Region
        if sales["by_category"]:
            pd.DataFrame(sales["by_category"]).to_excel(writer, sheet_name="By_Category", index=False)
        if regional["by_region"]:
            pd.DataFrame(regional["by_region"]).to_excel(writer, sheet_name="By_Region", index=False)

        # Sheet 4: Products
        if products["top_products"]:
            pd.DataFrame(products["top_products"]).to_excel(writer, sheet_name="Top_Products", index=False)

        # Sheet 5: Customers
        if customers["top_customers"]:
            pd.DataFrame(customers["top_customers"]).to_excel(writer, sheet_name="Top_Customers", index=False)

        # Sheet 6: Cleaned Data Sample (up to 10,000 rows)
        df.head(10000).to_excel(writer, sheet_name="Dataset_Sample", index=False)

    buf.seek(0)
    return buf.getvalue()


def generate_pdf_report(
    df: pd.DataFrame,
    col_map: Dict[str, str],
    dataset_name: str,
    quality_score: Optional[float] = None,
) -> bytes:
    overview = compute_overview_kpis(df, col_map)
    sales = compute_sales_analytics(df, col_map)
    products = compute_product_analytics(df, col_map, limit=8)
    regional = compute_regional_analytics(df, col_map)
    kpis = overview["kpis"]

    buf = io.BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=letter, title=f"{dataset_name} - Executive Report")
    styles = getSampleStyleSheet()
    elements = []

    elements.append(Paragraph("Retail Analytics Cloud — Executive Report", styles["Title"]))
    safe_dataset_name = escape(str(dataset_name))
    elements.append(Paragraph(f"Dataset: <b>{safe_dataset_name}</b> | Generated: {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M UTC')}", styles["Normal"]))
    elements.append(Spacer(1, 12))

    # Executive Summary
    elements.append(Paragraph("1. Executive Summary & Key Performance Indicators", styles["Heading2"]))
    kpi_data = [
        ["Metric", "Value"],
        ["Total Rows Analyzed", f"{overview['row_count']:,}"],
        ["Data Quality Score", f"{quality_score} / 100" if quality_score is not None else "Not evaluated"],
        ["Total Revenue", f"${kpis['total_revenue']:,.2f}" if kpis["total_revenue"] is not None else "N/A"],
        ["Total Profit", f"${kpis['total_profit']:,.2f}" if kpis["total_profit"] is not None else "N/A"],
        ["Profit Margin", f"{kpis['profit_margin']}%" if kpis["profit_margin"] is not None else "N/A"],
        ["Total Orders", f"{kpis['total_orders']:,}" if kpis["total_orders"] is not None else "N/A"],
        ["Average Order Value", f"${kpis['avg_order_value']:,.2f}" if kpis["avg_order_value"] is not None else "N/A"],
        ["Total Customers", f"{kpis['total_customers']:,}" if kpis["total_customers"] is not None else "N/A"],
    ]
    t = Table(kpi_data, colWidths=[220, 220])
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#172554")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#CBD5E1")),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("PADDING", (0, 0), (-1, -1), 6),
    ]))
    elements.append(t)
    elements.append(Spacer(1, 14))

    # Category Breakdown
    if sales["by_category"]:
        elements.append(Paragraph("2. Sales by Category", styles["Heading2"]))
        cat_rows = [["Category", "Revenue", "Profit"]] + [
            [c["name"], f"${c['revenue']:,.2f}", f"${c['profit']:,.2f}" if c["profit"] is not None else "N/A"]
            for c in sales["by_category"][:10]
        ]
        ct = Table(cat_rows, colWidths=[180, 130, 130])
        ct.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#40577F")),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#CBD5E1")),
            ("PADDING", (0, 0), (-1, -1), 5),
        ]))
        elements.append(ct)
        elements.append(Spacer(1, 14))

    # Regional Breakdown
    if regional["by_region"]:
        elements.append(Paragraph("3. Regional Performance", styles["Heading2"]))
        reg_rows = [["Region", "Revenue", "Profit", "Margin"]] + [
            [
                r["name"],
                f"${r['revenue']:,.2f}",
                f"${r['profit']:,.2f}" if r["profit"] is not None else "N/A",
                f"{r['margin_pct']}%" if r["margin_pct"] is not None else "N/A",
            ]
            for r in regional["by_region"][:10]
        ]
        rt = Table(reg_rows, colWidths=[140, 110, 110, 80])
        rt.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#168C83")),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#CBD5E1")),
            ("PADDING", (0, 0), (-1, -1), 5),
        ]))
        elements.append(rt)
        elements.append(Spacer(1, 14))

    # Top Products
    if products["top_products"]:
        elements.append(Paragraph("4. Top Performing Products", styles["Heading2"]))
        prod_rows = [["Product", "Revenue", "Units"]] + [
            [p["product"][:40], f"${p['revenue']:,.2f}", str(p["units_sold"]) if p["units_sold"] is not None else "N/A"]
            for p in products["top_products"][:8]
        ]
        pt = Table(prod_rows, colWidths=[240, 120, 80])
        pt.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#172554")),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#CBD5E1")),
            ("PADDING", (0, 0), (-1, -1), 5),
        ]))
        elements.append(pt)
        elements.append(Spacer(1, 14))

    # Methodology & Limitations
    elements.append(Paragraph("5. Methodology & Limitations", styles["Heading2"]))
    elements.append(Paragraph(
        "All figures are computed directly from the uploaded dataset using mapped retail fields. "
        "No synthetic or imputed metrics are shown for unmapped columns.",
        styles["Normal"],
    ))
    if overview["limitations"]:
        for lim in overview["limitations"]:
            elements.append(Paragraph(f"• {escape(str(lim))}", styles["Normal"]))

    doc.build(elements)
    buf.seek(0)
    return buf.getvalue()
