import json
from typing import Any, Dict, List, Optional
import httpx
import pandas as pd
from app.core.config import settings
from app.services.analytics import (
    compute_customer_analytics,
    compute_overview_kpis,
    compute_product_analytics,
    compute_regional_analytics,
    compute_sales_analytics,
)
from app.services.segmentation import run_customer_segmentation


def build_verified_context(df: pd.DataFrame, col_map: Dict[str, str]) -> Dict[str, Any]:
    overview = compute_overview_kpis(df, col_map)
    sales = compute_sales_analytics(df, col_map, granularity="monthly")
    products = compute_product_analytics(df, col_map, limit=5)
    regional = compute_regional_analytics(df, col_map)
    customers = compute_customer_analytics(df, col_map, limit=5)
    seg = run_customer_segmentation(df, col_map)

    return {
        "kpis": overview["kpis"],
        "limitations": overview["limitations"],
        "top_categories": sales["by_category"][:5],
        "top_regions": regional["by_region"][:5],
        "top_products": products["top_products"][:5],
        "bottom_products": products["bottom_products"][:5],
        "customer_summary": customers.get("summary", {}),
        "segments_summary": seg.get("segments", []) if seg.get("supported") else [],
    }


def _deterministic_answer(question: str, ctx: Dict[str, Any]) -> Dict[str, Any]:
    q = question.lower()
    kpis = ctx["kpis"]
    cats = ctx["top_categories"]
    regs = ctx["top_regions"]
    prods = ctx["top_products"]
    segs = ctx["segments_summary"]

    answer_parts: List[str] = []
    follow_ups = [
        "Which category generates the highest revenue?",
        "Which region has the highest profit?",
        "What are the top-performing products?",
        "Which customer segments are at risk?",
    ]

    if "category" in q or "categories" in q:
        if cats:
            top = cats[0]
            answer_parts.append(
                f"The top revenue-generating category is **{top['name']}** with **\${top['revenue']:,.2f}** in revenue"
                + (f" and **\${top['profit']:,.2f}** in profit." if top.get("profit") is not None else ".")
            )
            if len(cats) > 1:
                others = ", ".join(f"{c['name']} (\${c['revenue']:,.2f})" for c in cats[1:4])
                answer_parts.append(f"Other leading categories: {others}.")
        else:
            answer_parts.append("Category data is not mapped in the current dataset.")

    elif "region" in q or "state" in q or "city" in q:
        if regs:
            by_prof = sorted(
                [r for r in regs if r.get("profit") is not None],
                key=lambda x: x["profit"],
                reverse=True,
            )
            if by_prof and "profit" in q:
                top = by_prof[0]
                answer_parts.append(
                    f"**{top['name']}** leads in profit with **\${top['profit']:,.2f}** (revenue: \${top['revenue']:,.2f}, margin: {top.get('margin_pct', 0)}%)."
                )
            else:
                top = regs[0]
                answer_parts.append(
                    f"**{top['name']}** leads in regional revenue with **\${top['revenue']:,.2f}**."
                )
        else:
            answer_parts.append("Regional columns are not mapped in the current dataset.")

    elif "product" in q or "item" in q or "best" in q or "top" in q:
        if prods:
            lines = [f"- **{p['product']}**: \${p['revenue']:,.2f} revenue" + (f", \${p['profit']:,.2f} profit" if p.get("profit") is not None else "") for p in prods[:5]]
            answer_parts.append("Top-performing products based on verified dataset totals:\n" + "\n".join(lines))
        else:
            answer_parts.append("Product columns are not mapped in the current dataset.")

    elif "risk" in q or "segment" in q or "customer" in q or "churn" in q:
        if segs:
            at_risk = [s for s in segs if s["segment_name"] in ("At Risk", "Hibernating")]
            if at_risk:
                lines = [f"- **{s['segment_name']}**: {s['customer_count']} customers (\${s['total_revenue']:,.2f} historical revenue, avg recency {s['avg_recency_days']} days)" for s in at_risk]
                answer_parts.append("Customers requiring retention attention:\n" + "\n".join(lines))
            else:
                lines = [f"- **{s['segment_name']}**: {s['customer_count']} customers ({s['revenue_share_pct']}% of revenue)" for s in segs]
                answer_parts.append("Customer segmentation breakdown:\n" + "\n".join(lines))
        elif ctx["customer_summary"]:
            cs = ctx["customer_summary"]
            answer_parts.append(
                f"There are **{cs.get('total_customers', 0)}** unique customers with a **{cs.get('repeat_rate_pct', 0)}%** repeat purchase rate and **\${cs.get('avg_customer_value', 0):,.2f}** average customer value."
            )
        else:
            answer_parts.append("Customer columns are not mapped in the current dataset.")

    else:
        rev = kpis.get("total_revenue")
        prof = kpis.get("total_profit")
        orders = kpis.get("total_orders")
        margin = kpis.get("profit_margin")
        summary = f"Dataset Overview: **{orders:,} orders**"
        if rev is not None:
            summary += f", **\${rev:,.2f}** total revenue"
        if prof is not None:
            summary += f", **\${prof:,.2f}** total profit ({margin}% margin)"
        summary += "."
        answer_parts.append(summary)
        if cats:
            answer_parts.append(f"Leading category: **{cats[0]['name']}** (\${cats[0]['revenue']:,.2f}).")
        if regs:
            answer_parts.append(f"Leading region: **{regs[0]['name']}** (\${regs[0]['revenue']:,.2f}).")

    return {
        "answer": "\n\n".join(answer_parts),
        "mode": "deterministic_analytical_engine",
        "follow_up_questions": follow_ups,
    }


async def generate_assistant_response(
    question: str,
    df: pd.DataFrame,
    col_map: Dict[str, str],
) -> Dict[str, Any]:
    ctx = build_verified_context(df, col_map)

    system_prompt = (
        "You are Retail Analytics Cloud AI Assistant. Answer the user's question ONLY using the "
        "verified statistics provided in the JSON context below. Never invent numbers or unsupported "
        "causal claims. Always cite exact figures from the context and suggest 2-3 concise follow-up questions.\n\n"
        f"VERIFIED CONTEXT:\n{json.dumps(ctx, default=str)}"
    )

    if settings.OPENAI_API_KEY:
        try:
            async with httpx.AsyncClient(timeout=20.0) as client:
                resp = await client.post(
                    "https://api.openai.com/v1/chat/completions",
                    headers={"Authorization": f"Bearer {settings.OPENAI_API_KEY}"},
                    json={
                        "model": settings.OPENAI_MODEL,
                        "messages": [
                            {"role": "system", "content": system_prompt},
                            {"role": "user", "content": question},
                        ],
                        "temperature": 0.2,
                    },
                )
                if resp.status_code == 200:
                    data = resp.json()
                    content = data["choices"][0]["message"]["content"]
                    return {
                        "answer": content,
                        "mode": "openai",
                        "follow_up_questions": [
                            "Which category has the highest profit margin?",
                            "How can we re-engage At Risk customers?",
                        ],
                        "verified_context": ctx,
                    }
        except Exception:
            pass

    if settings.GEMINI_API_KEY:
        try:
            async with httpx.AsyncClient(timeout=20.0) as client:
                url = f"https://generativelanguage.googleapis.com/v1beta/models/{settings.GEMINI_MODEL}:generateContent?key={settings.GEMINI_API_KEY}"
                resp = await client.post(
                    url,
                    json={
                        "contents": [{"parts": [{"text": f"{system_prompt}\n\nUser Question: {question}"}]}]
                    },
                )
                if resp.status_code == 200:
                    data = resp.json()
                    content = data["candidates"][0]["content"]["parts"][0]["text"]
                    return {
                        "answer": content,
                        "mode": "gemini",
                        "follow_up_questions": [
                            "Which region has the highest profit?",
                            "What are the top-performing products?",
                        ],
                        "verified_context": ctx,
                    }
        except Exception:
            pass

    fallback = _deterministic_answer(question, ctx)
    fallback["verified_context"] = ctx
    return fallback
