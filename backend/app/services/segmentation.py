from typing import Any, Dict, List, Optional
import numpy as np
import pandas as pd
from sklearn.cluster import KMeans
from sklearn.metrics import silhouette_score
from sklearn.preprocessing import StandardScaler


def run_customer_segmentation(
    df: pd.DataFrame,
    col_map: Dict[str, str],
    n_clusters: Optional[int] = None,
) -> Dict[str, Any]:
    rev = {v: k for k, v in col_map.items() if v and k in df.columns}
    cust_col = rev.get("customer_id") or rev.get("customer_name")
    date_col = rev.get("order_date")
    sales_col = rev.get("sales")
    order_col = rev.get("order_id")

    if not cust_col or not date_col or not sales_col:
        return {
            "supported": False,
            "reason": "Customer segmentation requires mapped Customer ID/Name, Order Date, and Sales columns.",
        }

    work = df.copy()
    work[date_col] = pd.to_datetime(work[date_col], errors="coerce", format="mixed")
    work[sales_col] = pd.to_numeric(
        work[sales_col].astype(str).str.replace(",", "", regex=False).str.replace("$", "", regex=False),
        errors="coerce",
    )
    work = work.dropna(subset=[cust_col, date_col, sales_col])

    if work[cust_col].nunique() < 6:
        return {
            "supported": False,
            "reason": "At least 6 unique customers with valid dates and sales are required for K-Means segmentation.",
        }

    snapshot_date = work[date_col].max() + pd.Timedelta(days=1)

    rfm = work.groupby(cust_col).agg(
        recency=(date_col, lambda x: (snapshot_date - x.max()).days),
        frequency=(order_col if order_col else date_col, "nunique" if order_col else "count"),
        monetary=(sales_col, "sum"),
    ).reset_index()

    rfm = rfm[rfm["monetary"] >= 0].reset_index(drop=True)
    if len(rfm) < 6:
        return {
            "supported": False,
            "reason": "Insufficient non-negative customer records for segmentation.",
        }

    features = rfm[["recency", "frequency", "monetary"]].values
    scaler = StandardScaler()
    scaled = scaler.fit_transform(features)

    max_k = min(6, len(rfm) - 1)
    elbow_curve: List[Dict[str, Any]] = []
    best_k = 3
    best_sil = -1.0

    for k in range(2, max_k + 1):
        km = KMeans(n_clusters=k, random_state=42, n_init=10)
        labels = km.fit_predict(scaled)
        sil = float(silhouette_score(scaled, labels)) if len(set(labels)) > 1 else 0.0
        elbow_curve.append({
            "k": k,
            "inertia": round(float(km.inertia_), 2),
            "silhouette_score": round(sil, 4),
        })
        if sil > best_sil:
            best_sil = sil
            best_k = k

    chosen_k = n_clusters if (n_clusters and 2 <= n_clusters <= max_k) else best_k
    final_km = KMeans(n_clusters=chosen_k, random_state=42, n_init=10)
    rfm["cluster"] = final_km.fit_predict(scaled)
    final_sil = round(float(silhouette_score(scaled, rfm["cluster"])), 4) if len(set(rfm["cluster"])) > 1 else 0.0

    # Assign meaningful labels based on cluster characteristics (lower recency & higher monetary/freq = better)
    cluster_stats = rfm.groupby("cluster").agg(
        count=(cust_col, "count"),
        avg_recency=("recency", "mean"),
        avg_frequency=("frequency", "mean"),
        avg_monetary=("monetary", "mean"),
        total_revenue=("monetary", "sum"),
    ).reset_index()

    # Rank clusters by composite RFM score
    cluster_stats["score"] = (
        (-cluster_stats["avg_recency"].rank())
        + cluster_stats["avg_frequency"].rank()
        + cluster_stats["avg_monetary"].rank()
    )
    cluster_stats = cluster_stats.sort_values("score", ascending=False).reset_index(drop=True)

    label_pool = [
        "Champions",
        "Loyal Customers",
        "Potential Loyalists",
        "New Customers",
        "At Risk",
        "Hibernating",
    ]
    cluster_label_map: Dict[int, str] = {}
    for idx, row in cluster_stats.iterrows():
        c_id = int(row["cluster"])
        if idx == 0:
            cluster_label_map[c_id] = "Champions"
        elif idx == len(cluster_stats) - 1:
            cluster_label_map[c_id] = "Hibernating" if row["avg_recency"] > rfm["recency"].median() else "At Risk"
        else:
            cluster_label_map[c_id] = label_pool[min(idx, len(label_pool) - 1)]

    rfm["segment"] = rfm["cluster"].map(cluster_label_map)
    total_rev_all = float(rfm["monetary"].sum()) or 1.0

    segments_summary = []
    for _, row in cluster_stats.iterrows():
        c_id = int(row["cluster"])
        rev_sum = float(row["total_revenue"])
        segments_summary.append({
            "cluster_id": c_id,
            "segment_name": cluster_label_map[c_id],
            "customer_count": int(row["count"]),
            "pct_customers": round((int(row["count"]) / len(rfm)) * 100, 2),
            "total_revenue": round(rev_sum, 2),
            "revenue_share_pct": round((rev_sum / total_rev_all) * 100, 2),
            "avg_recency_days": round(float(row["avg_recency"]), 1),
            "avg_frequency": round(float(row["avg_frequency"]), 2),
            "avg_monetary": round(float(row["avg_monetary"]), 2),
        })

    customer_rows = [
        {
            "customer": str(r[cust_col]),
            "recency_days": int(r["recency"]),
            "frequency": int(r["frequency"]),
            "monetary": round(float(r["monetary"]), 2),
            "segment": r["segment"],
        }
        for _, r in rfm.sort_values("monetary", ascending=False).head(500).iterrows()
    ]

    return {
        "supported": True,
        "num_clusters": chosen_k,
        "recommended_k": best_k,
        "silhouette_score": final_sil,
        "total_customers_segmented": int(len(rfm)),
        "elbow_curve": elbow_curve,
        "segments": segments_summary,
        "customers": customer_rows,
    }
