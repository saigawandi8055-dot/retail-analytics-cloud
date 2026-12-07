from typing import Any, Dict, List, Tuple
import numpy as np
import pandas as pd


def apply_cleaning_operations(
    df: pd.DataFrame,
    operations: List[str],
    column_mappings: Dict[str, str],
) -> Tuple[pd.DataFrame, int, List[Dict[str, Any]]]:
    """
    Apply non-destructive cleaning operations on a copy of df.
    Returns (cleaned_df, total_rows_affected, summary_per_op).
    """
    cleaned = df.copy()
    total_affected = 0
    details: List[Dict[str, Any]] = []
    reverse_map = {v: k for k, v in column_mappings.items() if v}

    for op in operations:
        if op == "remove_duplicates":
            before = len(cleaned)
            cleaned = cleaned.drop_duplicates().reset_index(drop=True)
            diff = before - len(cleaned)
            total_affected += diff
            details.append({"operation": op, "rows_affected": diff})

        elif op == "trim_whitespace":
            obj_cols = cleaned.select_dtypes(include=["object", "string"]).columns
            changed = 0
            for col in obj_cols:
                s = cleaned[col]
                mask = s.notna()
                stripped = s[mask].astype(str).str.strip()
                diff = int((s[mask].astype(str) != stripped).sum())
                changed += diff
                cleaned.loc[mask, col] = stripped
            total_affected += changed
            details.append({"operation": op, "rows_affected": changed})

        elif op == "fill_missing":
            filled = 0
            for col in cleaned.columns:
                na_cnt = int(cleaned[col].isna().sum())
                if na_cnt == 0:
                    continue
                if pd.api.types.is_numeric_dtype(cleaned[col]):
                    med = cleaned[col].median()
                    cleaned[col] = cleaned[col].fillna(0 if pd.isna(med) else med)
                else:
                    cleaned[col] = cleaned[col].fillna("Unknown")
                filled += na_cnt
            total_affected += filled
            details.append({"operation": op, "rows_affected": filled})

        elif op == "drop_missing_rows":
            before = len(cleaned)
            cleaned = cleaned.dropna().reset_index(drop=True)
            diff = before - len(cleaned)
            total_affected += diff
            details.append({"operation": op, "rows_affected": diff})

        elif op == "standardize_numeric":
            changed = 0
            for num_field in ("sales", "quantity", "discount", "profit"):
                col = reverse_map.get(num_field)
                if col and col in cleaned.columns:
                    cleaned_str = (
                        cleaned[col]
                        .astype(str)
                        .str.replace(",", "", regex=False)
                        .str.replace("$", "", regex=False)
                        .str.strip()
                    )
                    parsed = pd.to_numeric(cleaned_str, errors="coerce")
                    changed += int(parsed.isna().sum())
                    cleaned[col] = parsed
            total_affected += changed
            details.append({"operation": op, "rows_affected": changed})

        elif op == "standardize_dates":
            changed = 0
            for date_field in ("order_date", "ship_date"):
                col = reverse_map.get(date_field)
                if col and col in cleaned.columns:
                    parsed = pd.to_datetime(cleaned[col], errors="coerce", format="mixed")
                    changed += int(parsed.isna().sum())
                    cleaned[col] = parsed.dt.strftime("%Y-%m-%d")
            total_affected += changed
            details.append({"operation": op, "rows_affected": changed})

        elif op == "remove_negative_sales":
            before = len(cleaned)
            for num_field in ("sales", "quantity"):
                col = reverse_map.get(num_field)
                if col and col in cleaned.columns:
                    num = pd.to_numeric(cleaned[col], errors="coerce")
                    cleaned = cleaned[num.isna() | (num >= 0)]
            cleaned = cleaned.reset_index(drop=True)
            diff = before - len(cleaned)
            total_affected += diff
            details.append({"operation": op, "rows_affected": diff})

    return cleaned, total_affected, details
