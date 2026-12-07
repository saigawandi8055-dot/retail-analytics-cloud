import re
from typing import Dict, List, Optional, Tuple

RETAIL_FIELDS: Dict[str, List[str]] = {
    "order_id": ["order id", "order_id", "orderid", "invoice", "invoice no", "invoiceno", "transaction id", "receipt"],
    "order_date": ["order date", "order_date", "orderdate", "date", "transaction date", "invoice date", "purchase date", "created at"],
    "ship_date": ["ship date", "ship_date", "shipdate", "shipping date", "delivery date"],
    "customer_id": ["customer id", "customer_id", "customerid", "cust id", "client id", "user id", "buyer id"],
    "customer_name": ["customer name", "customer_name", "customername", "client name", "buyer name", "customer"],
    "product_id": ["product id", "product_id", "productid", "sku", "item id", "item code", "stockcode"],
    "product_name": ["product name", "product_name", "productname", "item name", "description", "product", "item"],
    "category": ["category", "product category", "department", "main category"],
    "sub_category": ["sub-category", "sub_category", "subcategory", "sub category", "product sub-category"],
    "sales": ["sales", "revenue", "total", "amount", "total sales", "net sales", "gross sales", "price", "unit price", "line total"],
    "quantity": ["quantity", "qty", "units", "units sold", "count", "item quantity"],
    "discount": ["discount", "discount amount", "discount pct", "promo"],
    "profit": ["profit", "net profit", "margin", "gross profit", "earnings"],
    "region": ["region", "territory", "area", "zone", "market"],
    "state": ["state", "province", "state/province"],
    "city": ["city", "town", "municipality"],
    "segment": ["segment", "customer segment", "tier", "channel"],
}

AUTO_APPLY_THRESHOLD = 0.75


def _normalize(name: str) -> str:
    return re.sub(r"[^a-z0-9]+", " ", name.lower()).strip()


def infer_column_mapping(column_name: str, detected_dtype: str) -> Tuple[Optional[str], float, bool]:
    norm = _normalize(column_name)
    best_field: Optional[str] = None
    best_score: float = 0.0

    for field, aliases in RETAIL_FIELDS.items():
        for idx, alias in enumerate(aliases):
            norm_alias = _normalize(alias)
            if norm == norm_alias:
                score = 0.98 if idx == 0 else 0.92
            elif norm_alias in norm or norm in norm_alias:
                overlap = min(len(norm), len(norm_alias)) / max(len(norm), len(norm_alias), 1)
                score = 0.65 + 0.25 * overlap
            else:
                tokens_col = set(norm.split())
                tokens_alias = set(norm_alias.split())
                if tokens_col and tokens_alias:
                    jaccard = len(tokens_col & tokens_alias) / len(tokens_col | tokens_alias)
                    score = jaccard * 0.85
                else:
                    score = 0.0

            if score > best_score:
                best_score = score
                best_field = field

    # Type sanity adjustments
    if best_field in ("sales", "quantity", "discount", "profit") and detected_dtype == "text":
        best_score *= 0.6
    if best_field in ("order_date", "ship_date") and detected_dtype not in ("datetime", "text"):
        best_score *= 0.4

    best_score = round(min(best_score, 0.99), 3)
    if best_score < 0.45:
        return None, best_score, False

    auto_confirmed = best_score >= AUTO_APPLY_THRESHOLD
    return (best_field if auto_confirmed else best_field), best_score, auto_confirmed
