import json
import re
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

DATASET_KEYWORDS = re.compile(
    r"\b(dataset|sales|revenue|profit|margin|orders?|customers?|products?|categor(y|ies)|"
    r"sub-?categor(y|ies)|regions?|states?|cit(y|ies)|segments?|rfm|forecast(ing)?|"
    r"discount|units?|quantity|top[- ]performing|at[- ]risk|churn|quality|uploaded|csv|excel)\b",
    re.IGNORECASE,
)


def is_dataset_related_question(question: str, has_dataset: bool) -> bool:
    if not has_dataset:
        return False
    return bool(DATASET_KEYWORDS.search(question))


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


def _deterministic_dataset_answer(question: str, ctx: Dict[str, Any]) -> Dict[str, Any]:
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
        "Which customers are at risk?",
    ]

    if "category" in q or "categories" in q:
        if cats:
            top = cats[0]
            answer_parts.append(
                f"The top revenue-generating category is **{top['name']}** with **${top['revenue']:,.2f}** in revenue"
                + (f" and **${top['profit']:,.2f}** in profit." if top.get("profit") is not None else ".")
            )
            if len(cats) > 1:
                others = ", ".join(f"{c['name']} (${c['revenue']:,.2f})" for c in cats[1:4])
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
                    f"**{top['name']}** leads in profit with **${top['profit']:,.2f}** (revenue: ${top['revenue']:,.2f}, margin: {top.get('margin_pct', 0)}%)."
                )
            else:
                top = regs[0]
                answer_parts.append(
                    f"**{top['name']}** leads in regional revenue with **${top['revenue']:,.2f}**."
                )
        else:
            answer_parts.append("Regional columns are not mapped in the current dataset.")

    elif "product" in q or "item" in q or "best" in q or "top" in q:
        if prods:
            lines = [
                f"- **{p['product']}**: ${p['revenue']:,.2f} revenue"
                + (f", ${p['profit']:,.2f} profit" if p.get("profit") is not None else "")
                for p in prods[:5]
            ]
            answer_parts.append("Top-performing products based on verified dataset totals:\n" + "\n".join(lines))
        else:
            answer_parts.append("Product columns are not mapped in the current dataset.")

    elif "risk" in q or "segment" in q or "customer" in q or "churn" in q:
        if segs:
            at_risk = [s for s in segs if s["segment_name"] in ("At Risk", "Hibernating")]
            if at_risk:
                lines = [
                    f"- **{s['segment_name']}**: {s['customer_count']} customers (${s['total_revenue']:,.2f} historical revenue, avg recency {s['avg_recency_days']} days)"
                    for s in at_risk
                ]
                answer_parts.append("Customers requiring retention attention:\n" + "\n".join(lines))
            else:
                lines = [
                    f"- **{s['segment_name']}**: {s['customer_count']} customers ({s['revenue_share_pct']}% of revenue)"
                    for s in segs
                ]
                answer_parts.append("Customer segmentation breakdown:\n" + "\n".join(lines))
        elif ctx["customer_summary"]:
            cs = ctx["customer_summary"]
            answer_parts.append(
                f"There are **{cs.get('total_customers', 0)}** unique customers with a **{cs.get('repeat_rate_pct', 0)}%** repeat purchase rate and **${cs.get('avg_customer_value', 0):,.2f}** average customer value."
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
            summary += f", **${rev:,.2f}** total revenue"
        if prof is not None:
            summary += f", **${prof:,.2f}** total profit ({margin}% margin)"
        summary += "."
        answer_parts.append(summary)
        if cats:
            answer_parts.append(f"Leading category: **{cats[0]['name']}** (${cats[0]['revenue']:,.2f}).")
        if regs:
            answer_parts.append(f"Leading region: **{regs[0]['name']}** (${regs[0]['revenue']:,.2f}).")

    notice = (
        "*Note: General AI mode is unavailable because `GEMINI_API_KEY` is not configured. "
        "Showing verified results from the deterministic dataset analytics engine.*"
    )
    return {
        "answer": "\n\n".join(answer_parts) + f"\n\n{notice}",
        "mode": "dataset_deterministic_fallback",
        "general_ai_available": False,
        "used_dataset_context": True,
        "follow_up_questions": follow_ups,
    }


async def generate_assistant_response(
    question: str,
    df: Optional[pd.DataFrame] = None,
    col_map: Optional[Dict[str, str]] = None,
    history: Optional[List[Dict[str, str]]] = None,
) -> Dict[str, Any]:
    has_dataset = df is not None and col_map is not None
    use_dataset = is_dataset_related_question(question, has_dataset)

    ctx: Optional[Dict[str, Any]] = None
    if use_dataset and df is not None and col_map is not None:
        ctx = build_verified_context(df, col_map)

    system_instruction = (
        "You are a helpful, knowledgeable, general-purpose AI assistant inside Retail Analytics Cloud "
        "(similar to Google Gemini or ChatGPT). You can answer any general knowledge, programming, "
        "science, math, writing, planning, or business question clearly and accurately.\n"
    )
    if ctx is not None:
        system_instruction += (
            "\nThe user's question relates to their currently selected retail dataset. "
            "Use ONLY the verified dataset statistics below when citing numbers from their dataset, "
            "and never fabricate dataset figures:\n"
            f"VERIFIED DATASET CONTEXT:\n{json.dumps(ctx, default=str)}"
        )

    # Primary LLM: Google Gemini API
    if settings.GEMINI_API_KEY:
        try:
            contents: List[Dict[str, Any]] = []
            if history:
                for msg in history[-12:]:
                    role = "model" if msg["role"] == "assistant" else "user"
                    contents.append({"role": role, "parts": [{"text": msg["content"]}]})
            contents.append({"role": "user", "parts": [{"text": question}]})

            url = (
                f"https://generativelanguage.googleapis.com/v1beta/models/"
                f"{settings.GEMINI_MODEL}:generateContent?key={settings.GEMINI_API_KEY}"
            )
            payload: Dict[str, Any] = {
                "system_instruction": {"parts": [{"text": system_instruction}]},
                "contents": contents,
            }
            async with httpx.AsyncClient(timeout=30.0) as client:
                resp = await client.post(url, json=payload)
                if resp.status_code == 200:
                    data = resp.json()
                    candidates = data.get("candidates", [])
                    if candidates:
                        parts = candidates[0].get("content", {}).get("parts", [])
                        text = "".join(p.get("text", "") for p in parts).strip()
                        if text:
                            return {
                                "answer": text,
                                "mode": "gemini",
                                "general_ai_available": True,
                                "used_dataset_context": use_dataset,
                                "follow_up_questions": (
                                    [
                                        "Which category has the highest profit margin?",
                                        "Which customer segments are at risk?",
                                    ]
                                    if use_dataset
                                    else []
                                ),
                            }
        except Exception as exc:
            gemini_error = str(exc)
        else:
            gemini_error = "Gemini API returned an unexpected response."
    else:
        gemini_error = "GEMINI_API_KEY is not configured."

    # Gemini is unavailable: do NOT pretend the deterministic engine is a general AI
    if use_dataset and ctx is not None:
        fallback = _deterministic_dataset_answer(question, ctx)
        return fallback

    return {
        "answer": (
            f"**General AI mode is currently unavailable** ({gemini_error}).\n\n"
            "To enable full general-purpose conversational AI, set `GEMINI_API_KEY` in the backend `.env` file "
            "and restart the backend.\n\n"
            + (
                "You currently have a dataset selected—you can still ask dataset-specific questions "
                "(e.g., *\"Which category generates the highest revenue?\"* or *\"Which customers are at risk?\"*) "
                "using the deterministic dataset analytics engine."
                if has_dataset
                else "If you upload and select a retail dataset, you can also run deterministic dataset analytics."
            )
        ),
        "mode": "general_ai_unavailable",
        "general_ai_available": False,
        "used_dataset_context": False,
        "follow_up_questions": (
            [
                "Which category generates the highest revenue?",
                "Which region has the highest profit?",
            ]
            if has_dataset
            else []
        ),
    }
