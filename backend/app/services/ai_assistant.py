import asyncio
import json
import logging
import re
import time
from typing import Any, AsyncGenerator, Dict, List, Optional
import pandas as pd
from app.core.config import settings
from app.services.ai_providers import get_provider_chain
from app.services.analytics import (
    compute_customer_analytics,
    compute_overview_kpis,
    compute_product_analytics,
    compute_regional_analytics,
    compute_sales_analytics,
)
from app.services.segmentation import run_customer_segmentation

logger = logging.getLogger("retail_analytics.assistant")

DATASET_KEYWORDS = re.compile(
    r"\b(dataset|active data|my data|this data|sales|revenue|profit|profitability|margin|"
    r"orders?|customers?|products?|categor(y|ies)|sub-?categor(y|ies)|regions?|states?|cit(y|ies)|"
    r"segments?|rfm|forecast(ing)?|discount|units?|quantity|top[- ]performing|at[- ]risk|churn|"
    r"quality|uploaded|csv|excel|anomal(y|ies)|unusual|patterns?|trends?)\b",
    re.IGNORECASE,
)

COMPLEX_TASK_KEYWORDS = re.compile(
    r"\b(detailed business report|extensive statistical|full dataset audit|comprehensive analysis|"
    r"multi-section|deep dive|executive summary)\b",
    re.IGNORECASE,
)

# Cache verified dataset summaries to avoid recomputing on every follow-up message
_CONTEXT_CACHE: Dict[str, Dict[str, Any]] = {}


def is_dataset_related_question(question: str, has_dataset: bool) -> bool:
    if not has_dataset:
        return False
    return bool(DATASET_KEYWORDS.search(question))


def is_complex_task(question: str) -> bool:
    return bool(COMPLEX_TASK_KEYWORDS.search(question)) or len(question) > 600


def build_verified_context(
    df: pd.DataFrame,
    col_map: Dict[str, str],
    dataset_name: str = "Active Dataset",
    cache_key: Optional[str] = None,
) -> Dict[str, Any]:
    if cache_key and cache_key in _CONTEXT_CACHE:
        return _CONTEXT_CACHE[cache_key]

    overview = compute_overview_kpis(df, col_map)
    sales = compute_sales_analytics(df, col_map, granularity="monthly")
    products = compute_product_analytics(df, col_map, limit=5)
    regional = compute_regional_analytics(df, col_map)
    customers = compute_customer_analytics(df, col_map, limit=5)
    seg = run_customer_segmentation(df, col_map)

    ctx = {
        "dataset_name": dataset_name,
        "row_count": int(len(df)),
        "columns": [
            {"name": str(c), "dtype": str(df[c].dtype), "mapped_field": col_map.get(str(c))}
            for c in df.columns
        ],
        "kpis": overview["kpis"],
        "limitations": overview["limitations"],
        "monthly_trends": sales["trends"][-12:],
        "top_categories": sales["by_category"][:5],
        "top_regions": regional["by_region"][:5],
        "top_products": products["top_products"][:5],
        "bottom_products": products["bottom_products"][:5],
        "customer_summary": customers.get("summary", {}),
        "segments_summary": seg.get("segments", []) if seg.get("supported") else [],
    }
    if cache_key:
        if len(_CONTEXT_CACHE) > 50:
            _CONTEXT_CACHE.clear()
        _CONTEXT_CACHE[cache_key] = ctx
    return ctx


def _build_system_instruction(ctx: Optional[Dict[str, Any]]) -> str:
    base = (
        "You are a helpful, knowledgeable, general-purpose AI assistant inside Retail Analytics Cloud. "
        "Answer general knowledge, programming, science, math, writing, business, and conversational "
        "questions clearly, concisely, and accurately.\n"
    )
    if ctx is not None:
        base += (
            "\nThe user's question relates to their active retail dataset. "
            "Use ONLY the verified statistics and column metadata below when citing dataset figures, "
            "explain your reasoning clearly, and state explicitly if a requested column is missing. "
            "Never fabricate dataset numbers:\n"
            f"VERIFIED DATASET CONTEXT:\n{json.dumps(ctx, default=str)}"
        )
    return base


def _deterministic_dataset_answer(
    question: str,
    ctx: Dict[str, Any],
    notice: str,
    mode: str = "dataset_deterministic_fallback",
) -> Dict[str, Any]:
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

    elif "region" in q or "state" in q or "city" in q or "perform" in q:
        if regs:
            by_prof = sorted(
                [r for r in regs if r.get("profit") is not None],
                key=lambda x: x["profit"],
                reverse=True,
            )
            if by_prof and ("profit" in q or "best" in q):
                top = by_prof[0]
                answer_parts.append(
                    f"**{top['name']}** is the top-performing region with **${top['profit']:,.2f}** profit "
                    f"(revenue: ${top['revenue']:,.2f}, margin: {top.get('margin_pct', 0)}%)."
                )
            else:
                top = regs[0]
                answer_parts.append(
                    f"**{top['name']}** leads in regional revenue with **${top['revenue']:,.2f}**."
                )
        else:
            answer_parts.append("Regional columns are not mapped in the current dataset.")

    elif "product" in q or "item" in q or "top five" in q or "top 5" in q:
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

    elif "recommend" in q or "profitability" in q or "improve" in q:
        rev = kpis.get("total_revenue")
        prof = kpis.get("total_profit")
        margin = kpis.get("profit_margin")
        answer_parts.append(
            f"Based on your active dataset (**${rev:,.2f}** revenue, **${prof:,.2f}** profit, **{margin}%** margin):"
            if rev is not None and prof is not None
            else "Recommendations based on your active dataset:"
        )
        if cats:
            answer_parts.append(f"- Focus inventory and marketing on top category **{cats[0]['name']}** (${cats[0]['revenue']:,.2f} revenue).")
        if regs:
            answer_parts.append(f"- Replicate high-performing regional playbooks from **{regs[0]['name']}**.")
        if ctx.get("bottom_products"):
            answer_parts.append(f"- Review pricing/discounting on lower-performing items like **{ctx['bottom_products'][0]['product']}**.")

    else:
        rev = kpis.get("total_revenue")
        prof = kpis.get("total_profit")
        orders = kpis.get("total_orders")
        margin = kpis.get("profit_margin")
        units = kpis.get("units_sold")
        custs = kpis.get("total_customers")
        summary = f"Dataset Overview (**{ctx.get('dataset_name', 'Active Dataset')}**): **{orders:,} orders**"
        if rev is not None:
            summary += f", **${rev:,.2f}** total revenue"
        if prof is not None:
            summary += f", **${prof:,.2f}** total profit ({margin}% margin)"
        if custs is not None:
            summary += f", **{custs:,}** unique customers"
        if units is not None:
            summary += f", **{units:,}** units sold"
        summary += "."
        answer_parts.append(summary)
        if cats:
            answer_parts.append(f"Leading category: **{cats[0]['name']}** (${cats[0]['revenue']:,.2f}).")
        if regs:
            answer_parts.append(f"Leading region: **{regs[0]['name']}** (${regs[0]['revenue']:,.2f}).")

    return {
        "answer": "\n\n".join(answer_parts) + f"\n\n*{notice}*",
        "mode": mode,
        "provider": None,
        "model": None,
        "fallback_used": False,
        "demo_mode": mode == "offline_demo",
        "general_ai_available": False,
        "used_dataset_context": True,
        "follow_up_questions": follow_ups,
    }


def generate_offline_demo_response(
    question: str,
    ctx: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """
    Offline Demo Mode: provides prepared general-purpose demonstrations and real dataset
    calculations without internet or external AI API keys. Never claims to be Gemini.
    """
    q = question.lower().strip()

    if ctx is not None:
        return _deterministic_dataset_answer(
            question,
            ctx,
            "OFFLINE DEMO MODE: Computed directly from your active dataset using the local analytical engine (not generated by Gemini).",
            mode="offline_demo",
        )

    demo_tag = "*OFFLINE DEMO MODE — Prepared demonstration response (not generated by Gemini).*"

    if "prime" in q or ("python" in q and "sort" not in q):
        answer = (
            "### Python Prime Number Checker\n"
            "```python\n"
            "def is_prime(n: int) -> bool:\n"
            "    if n <= 1:\n"
            "        return False\n"
            "    if n <= 3:\n"
            "        return True\n"
            "    if n % 2 == 0 or n % 3 == 0:\n"
            "        return False\n"
            "    i = 5\n"
            "    while i * i <= n:\n"
            "        if n % i == 0 or n % (i + 2) == 0:\n"
            "            return False\n"
            "        i += 6\n"
            "    return True\n\n"
            "print([x for x in range(1, 30) if is_prime(x)])\n"
            "```\n"
            "This runs in $O(\\sqrt{n})$ time by checking divisibility up to $\\sqrt{n}$."
        )
    elif "sort" in q or "python" in q:
        answer = (
            "### Python List Sorting\n"
            "```python\n"
            "numbers = [42, 7, 19, 3, 25]\n"
            "sorted_asc = sorted(numbers)\n"
            "sorted_desc = sorted(numbers, reverse=True)\n"
            "print('Ascending:', sorted_asc)\n"
            "print('Descending:', sorted_desc)\n"
            "```"
        )
    elif "sql" in q and "nosql" in q:
        answer = (
            "### SQL vs. NoSQL Databases\n"
            "- **SQL (Relational)**: Fixed schema, tables with rows/columns, ACID transactions, ideal for structured financial and retail order data (e.g., PostgreSQL).\n"
            "- **NoSQL (Non-Relational)**: Flexible schema (documents, key-value, wide-column, graph), horizontal scaling, ideal for unstructured logs or high-velocity event streams (e.g., MongoDB, Redis)."
        )
    elif "machine learning" in q:
        answer = (
            "### Machine Learning Explained\n"
            "Machine learning enables software to learn patterns from historical data rather than following hardcoded rules:\n"
            "- **Supervised Learning**: Predicts labeled outcomes (e.g., forecasting next month's sales with XGBoost).\n"
            "- **Unsupervised Learning**: Discovers hidden structure (e.g., segmenting retail customers with RFM + K-Means clustering)."
        )
    elif "neural network" in q:
        answer = (
            "### Neural Networks in Simple Language\n"
            "A neural network is a layered system of connected mathematical units (neurons) that transforms inputs into predictions:\n"
            "1. **Input Layer** receives raw features (e.g., pixels or sales history).\n"
            "2. **Hidden Layers** apply weighted sums and activation functions to extract patterns.\n"
            "3. **Output Layer** produces the final prediction, refined iteratively via backpropagation."
        )
    elif "regression" in q:
        answer = (
            "### Regression Explained\n"
            "Regression predicts a continuous numerical value from one or more input features. For example, predicting **store revenue** from advertising spend and seasonality using $y = \\beta_0 + \\beta_1 x + \\epsilon$."
        )
    elif "data analytics" in q:
        answer = (
            "### What Is Data Analytics?\n"
            "Data analytics is the process of inspecting, cleaning, transforming, and modeling raw data to uncover actionable insights, support business decisions, and forecast future trends."
        )
    else:
        answer = (
            "### Offline Demo Mode Active\n"
            "You are currently in **Offline Demo Mode**, which works without internet connectivity or external AI API keys.\n\n"
            "Try one of the prepared demonstration prompts:\n"
            "- *What is data analytics?*\n"
            "- *Write a Python program to check prime numbers*\n"
            "- *What is the difference between SQL and NoSQL?*\n"
            "- *Explain machine learning*\n"
            "- Or upload/select a retail dataset to run real local dataset calculations."
        )

    return {
        "answer": f"{answer}\n\n{demo_tag}",
        "mode": "offline_demo",
        "provider": None,
        "model": None,
        "fallback_used": False,
        "demo_mode": True,
        "general_ai_available": False,
        "used_dataset_context": False,
        "follow_up_questions": [
            "What is data analytics?",
            "Write a Python program to check prime numbers",
            "Explain machine learning",
        ],
    }


async def generate_assistant_response(
    question: str,
    df: Optional[pd.DataFrame] = None,
    col_map: Optional[Dict[str, str]] = None,
    history: Optional[List[Dict[str, str]]] = None,
    dataset_name: str = "Active Dataset",
    dataset_cache_key: Optional[str] = None,
    demo_mode: bool = False,
) -> Dict[str, Any]:
    t_start = time.perf_counter()
    has_dataset = df is not None and col_map is not None
    use_dataset = is_dataset_related_question(question, has_dataset)

    t_ds0 = time.perf_counter()
    ctx: Optional[Dict[str, Any]] = None
    if use_dataset and df is not None and col_map is not None:
        ctx = await asyncio.to_thread(
            build_verified_context, df, col_map, dataset_name, dataset_cache_key
        )
    dataset_prep_ms = round((time.perf_counter() - t_ds0) * 1000, 1)

    if demo_mode:
        demo_res = generate_offline_demo_response(question, ctx=ctx)
        demo_res["timings"] = {
            "dataset_prep_ms": dataset_prep_ms,
            "provider_ms": 0.0,
            "total_ms": round((time.perf_counter() - t_start) * 1000, 1),
        }
        return demo_res

    system_instruction = _build_system_instruction(ctx)
    messages = (history[-12:] if history else []) + [{"role": "user", "content": question}]

    chain = get_provider_chain()
    configured_providers = [p for p in chain if p.is_configured()]

    if not configured_providers:
        missing_msg = (
            "No AI provider API key is configured. Set `GEMINI_API_KEY` (primary) and/or "
            "`GROQ_API_KEY` (secondary fallback) in `backend/.env`, or enable **Offline Demo Mode**."
        )
        if use_dataset and ctx is not None:
            res = _deterministic_dataset_answer(
                question,
                ctx,
                f"Live AI is unavailable: {missing_msg} Showing verified deterministic dataset analytics.",
            )
            res["timings"] = {
                "dataset_prep_ms": dataset_prep_ms,
                "provider_ms": 0.0,
                "total_ms": round((time.perf_counter() - t_start) * 1000, 1),
            }
            return res
        return {
            "answer": f"**General AI mode is unavailable.**\n\n{missing_msg}",
            "mode": "no_provider_configured",
            "provider": None,
            "model": None,
            "fallback_used": False,
            "demo_mode": False,
            "general_ai_available": False,
            "used_dataset_context": False,
            "follow_up_questions": [],
            "timings": {
                "dataset_prep_ms": dataset_prep_ms,
                "provider_ms": 0.0,
                "total_ms": round((time.perf_counter() - t_start) * 1000, 1),
            },
        }

    errors: List[str] = []
    t_prov0 = time.perf_counter()
    for idx, provider in enumerate(configured_providers):
        res = await provider.generate(
            system_instruction=system_instruction,
            messages=messages,
            timeout=settings.AI_TIMEOUT_SECONDS,
        )
        if res.ok:
            provider_ms = round((time.perf_counter() - t_prov0) * 1000, 1)
            total_ms = round((time.perf_counter() - t_start) * 1000, 1)
            logger.info(
                "AI chat completed provider=%s model=%s fallback=%s ds_ms=%.1f prov_ms=%.1f total_ms=%.1f",
                res.provider,
                res.model,
                idx > 0,
                dataset_prep_ms,
                provider_ms,
                total_ms,
            )
            return {
                "answer": res.text,
                "mode": res.provider,
                "provider": res.provider,
                "model": res.model,
                "fallback_used": idx > 0,
                "demo_mode": False,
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
                "timings": {
                    "dataset_prep_ms": dataset_prep_ms,
                    "provider_ms": provider_ms,
                    "total_ms": total_ms,
                },
            }
        errors.append(res.error)

    provider_ms = round((time.perf_counter() - t_prov0) * 1000, 1)
    error_summary = "; ".join(errors)
    if use_dataset and ctx is not None:
        res = _deterministic_dataset_answer(
            question,
            ctx,
            f"Live AI providers are currently unavailable ({error_summary}). Showing verified deterministic dataset analytics.",
        )
        res["timings"] = {
            "dataset_prep_ms": dataset_prep_ms,
            "provider_ms": provider_ms,
            "total_ms": round((time.perf_counter() - t_start) * 1000, 1),
        }
        return res

    return {
        "answer": (
            f"**AI providers are currently unavailable** ({error_summary}).\n\n"
            "You can click **Retry**, or switch to **Offline Demo Mode** for your demonstration."
        ),
        "mode": "provider_unavailable",
        "provider": None,
        "model": None,
        "fallback_used": False,
        "demo_mode": False,
        "general_ai_available": False,
        "used_dataset_context": False,
        "follow_up_questions": [],
        "timings": {
            "dataset_prep_ms": dataset_prep_ms,
            "provider_ms": provider_ms,
            "total_ms": round((time.perf_counter() - t_start) * 1000, 1),
        },
    }


async def stream_assistant_response(
    question: str,
    df: Optional[pd.DataFrame] = None,
    col_map: Optional[Dict[str, str]] = None,
    history: Optional[List[Dict[str, str]]] = None,
    dataset_name: str = "Active Dataset",
    dataset_cache_key: Optional[str] = None,
    demo_mode: bool = False,
) -> AsyncGenerator[Dict[str, Any], None]:
    t_start = time.perf_counter()
    has_dataset = df is not None and col_map is not None
    use_dataset = is_dataset_related_question(question, has_dataset)

    if use_dataset and is_complex_task(question):
        yield {"event": "status", "data": {"message": "Computing dataset aggregations & segments..."}}

    t_ds0 = time.perf_counter()
    ctx: Optional[Dict[str, Any]] = None
    if use_dataset and df is not None and col_map is not None:
        ctx = await asyncio.to_thread(
            build_verified_context, df, col_map, dataset_name, dataset_cache_key
        )
    dataset_prep_ms = round((time.perf_counter() - t_ds0) * 1000, 1)

    if demo_mode:
        demo_res = generate_offline_demo_response(question, ctx=ctx)
        yield {
            "event": "meta",
            "data": {
                "mode": demo_res["mode"],
                "provider": None,
                "model": None,
                "fallback_used": False,
                "demo_mode": True,
                "used_dataset_context": demo_res["used_dataset_context"],
            },
        }
        yield {"event": "chunk", "data": {"text": demo_res["answer"]}}
        yield {
            "event": "done",
            "data": {
                "mode": demo_res["mode"],
                "provider": None,
                "model": None,
                "fallback_used": False,
                "demo_mode": True,
                "general_ai_available": False,
                "used_dataset_context": demo_res["used_dataset_context"],
                "follow_up_questions": demo_res["follow_up_questions"],
                "full_text": demo_res["answer"],
                "timings": {
                    "dataset_prep_ms": dataset_prep_ms,
                    "provider_ms": 0.0,
                    "ttft_ms": round((time.perf_counter() - t_start) * 1000, 1),
                    "total_ms": round((time.perf_counter() - t_start) * 1000, 1),
                },
            },
        }
        return

    chain = get_provider_chain()
    configured_providers = [p for p in chain if p.is_configured()]

    if not configured_providers:
        res = await generate_assistant_response(
            question, df=df, col_map=col_map, history=history, dataset_name=dataset_name, dataset_cache_key=dataset_cache_key, demo_mode=False
        )
        yield {"event": "meta", "data": {"mode": res["mode"], "used_dataset_context": res["used_dataset_context"]}}
        yield {"event": "chunk", "data": {"text": res["answer"]}}
        yield {"event": "done", "data": {**res, "full_text": res["answer"]}}
        return

    system_instruction = _build_system_instruction(ctx)
    messages = (history[-12:] if history else []) + [{"role": "user", "content": question}]

    errors: List[str] = []
    t_prov0 = time.perf_counter()
    for idx, provider in enumerate(configured_providers):
        yield {
            "event": "meta",
            "data": {
                "mode": provider.name,
                "provider": provider.name,
                "fallback_used": idx > 0,
                "demo_mode": False,
                "used_dataset_context": use_dataset,
            },
        }
        full_chunks: List[str] = []
        ttft_ms: Optional[float] = None
        stream_failed = False

        async for ev in provider.stream_generate(system_instruction, messages, settings.AI_TIMEOUT_SECONDS):
            if ev["type"] == "chunk":
                if ttft_ms is None:
                    ttft_ms = round((time.perf_counter() - t_start) * 1000, 1)
                full_chunks.append(ev["text"])
                yield {"event": "chunk", "data": {"text": ev["text"]}}
            elif ev["type"] == "done":
                full_text = "".join(full_chunks)
                provider_ms = round((time.perf_counter() - t_prov0) * 1000, 1)
                total_ms = round((time.perf_counter() - t_start) * 1000, 1)
                logger.info(
                    "AI stream completed provider=%s model=%s fallback=%s ttft_ms=%.1f total_ms=%.1f",
                    ev["provider"],
                    ev["model"],
                    idx > 0,
                    ttft_ms or total_ms,
                    total_ms,
                )
                yield {
                    "event": "done",
                    "data": {
                        "mode": ev["provider"],
                        "provider": ev["provider"],
                        "model": ev["model"],
                        "fallback_used": idx > 0,
                        "demo_mode": False,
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
                        "full_text": full_text,
                        "timings": {
                            "dataset_prep_ms": dataset_prep_ms,
                            "provider_ms": provider_ms,
                            "ttft_ms": ttft_ms or total_ms,
                            "total_ms": total_ms,
                        },
                    },
                }
                return
            elif ev["type"] == "error":
                errors.append(ev["error"])
                stream_failed = True
                break

        if not stream_failed and not full_chunks:
            errors.append(f"{provider.name} produced no output.")

    # All configured providers failed
    error_summary = "; ".join(errors)
    if use_dataset and ctx is not None:
        res = _deterministic_dataset_answer(
            question,
            ctx,
            f"Live AI providers are currently unavailable ({error_summary}). Showing verified deterministic dataset analytics.",
        )
        yield {"event": "chunk", "data": {"text": res["answer"]}}
        yield {"event": "done", "data": {**res, "full_text": res["answer"]}}
        return

    unavailable_text = (
        f"**AI providers are currently unavailable** ({error_summary}).\n\n"
        "You can click **Retry**, or switch to **Offline Demo Mode** for your demonstration."
    )
    yield {"event": "chunk", "data": {"text": unavailable_text}}
    yield {
        "event": "done",
        "data": {
            "mode": "provider_unavailable",
            "provider": None,
            "model": None,
            "fallback_used": False,
            "demo_mode": False,
            "general_ai_available": False,
            "used_dataset_context": False,
            "follow_up_questions": [],
            "full_text": unavailable_text,
            "timings": {
                "dataset_prep_ms": dataset_prep_ms,
                "provider_ms": round((time.perf_counter() - t_prov0) * 1000, 1),
                "total_ms": round((time.perf_counter() - t_start) * 1000, 1),
            },
        },
    }
