from typing import Any, Dict, List
import numpy as np
import pandas as pd


def analyze_data_quality(df: pd.DataFrame, column_mappings: Dict[str, str]) -> Dict[str, Any]:
    """
    Compute documented data-quality score (0-100) and detailed issue breakdown.
    Methodology:
      - Start at 100.0
      - Deduct up to 35 pts for missing value ratio
      - Deduct up to 25 pts for duplicate row ratio
      - Deduct up to 20 pts for invalid dates / numeric values / suspicious negatives
      - Deduct up to 20 pts for IQR outlier density in key numeric columns
    """
    total_rows = len(df)
    total_cells = max(total_rows * len(df.columns), 1)

    # 1. Missing values
    missing_by_col = {
        str(col): int(df[col].isna().sum())
        for col in df.columns
        if int(df[col].isna().sum()) > 0
    }
    total_missing = sum(missing_by_col.values())
    missing_ratio = total_missing / total_cells
    missing_penalty = min(35.0, missing_ratio * 100.0 * 1.5)

    # 2. Duplicate rows
    duplicate_rows = int(df.duplicated().sum())
    dup_ratio = duplicate_rows / max(total_rows, 1)
    dup_penalty = min(25.0, dup_ratio * 100.0 * 1.5)

    # 3. Invalid dates / numeric / suspicious values
    invalid_issues: List[Dict[str, Any]] = []
    invalid_count = 0

    reverse_map = {v: k for k, v in column_mappings.items() if v}

    for date_field in ("order_date", "ship_date"):
        col = reverse_map.get(date_field)
        if col and col in df.columns:
            non_null = df[col].dropna()
            parsed = pd.to_datetime(non_null, errors="coerce", format="mixed")
            bad = int(parsed.isna().sum())
            if bad > 0:
                invalid_count += bad
                invalid_issues.append({
                    "column": col,
                    "issue": "invalid_dates",
                    "count": bad,
                    "message": f"{bad} values in '{col}' could not be parsed as valid dates.",
                })

    for num_field in ("sales", "quantity", "discount", "profit"):
        col = reverse_map.get(num_field)
        if col and col in df.columns:
            non_null = df[col].dropna()
            cleaned = non_null.astype(str).str.replace(",", "", regex=False).str.replace("$", "", regex=False)
            parsed = pd.to_numeric(cleaned, errors="coerce")
            bad = int(parsed.isna().sum())
            if bad > 0:
                invalid_count += bad
                invalid_issues.append({
                    "column": col,
                    "issue": "invalid_numeric",
                    "count": bad,
                    "message": f"{bad} values in '{col}' are non-numeric.",
                })
            if num_field in ("sales", "quantity"):
                neg = int((parsed.dropna() < 0).sum())
                if neg > 0:
                    invalid_count += neg
                    invalid_issues.append({
                        "column": col,
                        "issue": "suspicious_negative",
                        "count": neg,
                        "message": f"{neg} negative values found in '{col}'.",
                    })

    # Inconsistent whitespace/casing in categorical columns
    for cat_field in ("category", "sub_category", "region", "state", "city", "segment"):
        col = reverse_map.get(cat_field)
        if col and col in df.columns:
            s = df[col].dropna().astype(str)
            ws_issues = int((s != s.str.strip()).sum())
            if ws_issues > 0:
                invalid_issues.append({
                    "column": col,
                    "issue": "inconsistent_whitespace",
                    "count": ws_issues,
                    "message": f"{ws_issues} values in '{col}' have leading/trailing whitespace.",
                })

    invalid_ratio = invalid_count / max(total_rows, 1)
    invalid_penalty = min(20.0, invalid_ratio * 100.0)

    # 4. Outlier analysis (IQR)
    outliers_by_col: Dict[str, int] = {}
    total_outliers = 0
    numeric_cols = df.select_dtypes(include=[np.number]).columns.tolist()
    for col in numeric_cols[:8]:
        s = df[col].dropna()
        if len(s) < 10:
            continue
        q1 = float(s.quantile(0.25))
        q3 = float(s.quantile(0.75))
        iqr = q3 - q1
        if iqr > 0:
            lower = q1 - 1.5 * iqr
            upper = q3 + 1.5 * iqr
            cnt = int(((s < lower) | (s > upper)).sum())
            if cnt > 0:
                outliers_by_col[str(col)] = cnt
                total_outliers += cnt

    outlier_ratio = total_outliers / max(total_rows * max(len(numeric_cols), 1), 1)
    outlier_penalty = min(20.0, outlier_ratio * 100.0 * 1.5)

    score = round(max(0.0, 100.0 - missing_penalty - dup_penalty - invalid_penalty - outlier_penalty), 2)

    recommendations: List[Dict[str, Any]] = []
    if duplicate_rows > 0:
        recommendations.append({
            "operation": "remove_duplicates",
            "title": "Remove Duplicate Rows",
            "description": f"Remove {duplicate_rows} exact duplicate rows.",
            "impact_rows": duplicate_rows,
        })
    if total_missing > 0:
        recommendations.append({
            "operation": "fill_missing",
            "title": "Handle Missing Values",
            "description": f"Impute {total_missing} missing cells (median for numeric, 'Unknown' for text).",
            "impact_rows": total_missing,
        })
    if any(i["issue"] == "inconsistent_whitespace" for i in invalid_issues):
        recommendations.append({
            "operation": "trim_whitespace",
            "title": "Trim Whitespace & Standardize Text",
            "description": "Strip leading/trailing whitespace across text columns.",
            "impact_rows": sum(i["count"] for i in invalid_issues if i["issue"] == "inconsistent_whitespace"),
        })
    if any(i["issue"] == "suspicious_negative" for i in invalid_issues):
        recommendations.append({
            "operation": "remove_negative_sales",
            "title": "Filter Negative Sales/Quantity",
            "description": "Remove rows with negative sales or quantity values.",
            "impact_rows": sum(i["count"] for i in invalid_issues if i["issue"] == "suspicious_negative"),
        })

    return {
        "quality_score": score,
        "methodology": "100 - (missing_penalty[<=35] + duplicate_penalty[<=25] + invalid_value_penalty[<=20] + outlier_penalty[<=20])",
        "total_rows": total_rows,
        "total_columns": len(df.columns),
        "missing_values_total": total_missing,
        "missing_by_column": missing_by_col,
        "duplicate_rows": duplicate_rows,
        "outliers_by_column": outliers_by_col,
        "issues": invalid_issues,
        "recommendations": recommendations,
    }
