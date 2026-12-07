import io
from typing import Dict, List, Tuple
import pandas as pd
from fastapi import HTTPException, status


def read_dataframe_from_bytes(data: bytes, file_format: str) -> pd.DataFrame:
    try:
        if file_format == "csv":
            for encoding in ("utf-8", "utf-8-sig", "latin-1", "cp1252"):
                try:
                    df = pd.read_csv(io.BytesIO(data), encoding=encoding)
                    break
                except UnicodeDecodeError:
                    continue
            else:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Unable to decode CSV file encoding.",
                )
        elif file_format == "xlsx":
            df = pd.read_excel(io.BytesIO(data), engine="openpyxl")
        elif file_format == "xls":
            df = pd.read_excel(io.BytesIO(data), engine="xlrd")
        else:
            raise HTTPException(status_code=400, detail="Unsupported file format.")
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Failed to parse dataset: {str(exc)}",
        )

    if df.empty or len(df.columns) == 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Dataset contains no rows or columns.",
        )

    # Clean column names whitespace
    df.columns = [str(c).strip() for c in df.columns]
    return df


def read_dataframe_from_path(path: str, file_format: str) -> pd.DataFrame:
    with open(path, "rb") as f:
        data = f.read()
    # If saved as parquet/csv internally after cleaning, handle csv
    if path.endswith(".csv"):
        return read_dataframe_from_bytes(data, "csv")
    return read_dataframe_from_bytes(data, file_format)


def detect_column_dtype(series: pd.Series) -> str:
    if pd.api.types.is_bool_dtype(series):
        return "boolean"
    if pd.api.types.is_integer_dtype(series):
        return "integer"
    if pd.api.types.is_float_dtype(series):
        return "numeric"
    if pd.api.types.is_datetime64_any_dtype(series):
        return "datetime"

    non_null = series.dropna().astype(str)
    if len(non_null) == 0:
        return "text"

    # Try numeric
    num_parsed = pd.to_numeric(non_null.str.replace(",", "", regex=False).str.replace("$", "", regex=False), errors="coerce")
    if num_parsed.notna().mean() > 0.85:
        return "numeric"

    # Try datetime on a sample
    sample = non_null.head(100)
    dt_parsed = pd.to_datetime(sample, errors="coerce", format="mixed")
    if dt_parsed.notna().mean() > 0.8:
        return "datetime"

    return "text"


def profile_columns(df: pd.DataFrame) -> List[Dict]:
    profiles: List[Dict] = []
    for col in df.columns:
        series = df[col]
        dtype = detect_column_dtype(series)
        null_count = int(series.isna().sum())
        unique_count = int(series.nunique(dropna=True))
        samples = [
            str(v) for v in series.dropna().head(5).tolist()
        ]
        profiles.append(
            {
                "column_name": str(col),
                "detected_dtype": dtype,
                "null_count": null_count,
                "unique_count": unique_count,
                "sample_values": samples,
            }
        )
    return profiles
