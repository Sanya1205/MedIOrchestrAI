import hashlib
import datetime
import pandas as pd


def compute_hash(data_bytes: bytes) -> str:
    return hashlib.sha256(data_bytes).hexdigest()


def profile_dataset(filename: str, columns: list[str], df: pd.DataFrame, data_bytes: bytes = None) -> dict:
    row_count = len(df)
    col_count = len(columns)

    dataset_hash = compute_hash(data_bytes) if data_bytes else ""

    column_stats = []
    date_start = None
    date_end = None

    for col in columns:
        col_series = df[col] if col in df else pd.Series(dtype=object)
        null_count = int(col_series.isnull().sum())
        missing_pct = round((null_count / max(row_count, 1)) * 100, 2)
        unique_vals = int(col_series.nunique(dropna=True))

        non_null_vals = col_series.dropna()
        sample_vals = [str(x) for x in non_null_vals.iloc[:5]] if len(non_null_vals) > 0 else []

        # Simple type inference
        inferred_type = "string"
        if pd.api.types.is_numeric_dtype(col_series):
            inferred_type = "numeric"
        elif pd.api.types.is_bool_dtype(col_series):
            inferred_type = "boolean"
        elif pd.api.types.is_datetime64_any_dtype(col_series):
            inferred_type = "datetime"

        # Check datetime range if datetime
        if "time" in col.lower() or "date" in col.lower() or "in" in col.lower():
            try:
                dt_series = pd.to_datetime(col_series.dropna(), errors="coerce").dropna()
                if not dt_series.empty:
                    inferred_type = "datetime"
                    min_dt = dt_series.min()
                    max_dt = dt_series.max()
                    if date_start is None or min_dt < date_start:
                        date_start = min_dt
                    if date_end is None or max_dt > date_end:
                        date_end = max_dt
            except Exception:
                pass

        column_stats.append({
            "column_name": col,
            "detected_type": inferred_type,
            "example_values": sample_vals,
            "missing_pct": missing_pct,
            "unique_values": unique_vals,
        })

    return {
        "file_name": filename,
        "row_count": row_count,
        "column_count": col_count,
        "dataset_hash": dataset_hash,
        "date_range_start": date_start.isoformat() if isinstance(date_start, pd.Timestamp) else None,
        "date_range_end": date_end.isoformat() if isinstance(date_end, pd.Timestamp) else None,
        "columns": column_stats,
    }
