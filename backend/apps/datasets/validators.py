import pandas as pd


def validate_dataset_quality(columns: list[str], df: pd.DataFrame, column_mappings: list[dict] = None) -> dict:
    if df is None or len(df) == 0:
        return {
            "overall_score": 0.0,
            "missing_values_pct": 100.0,
            "duplicates_pct": 0.0,
            "invalid_values_pct": 0.0,
            "summary": {"total_rows": 0, "total_columns": len(columns)},
            "issues": [{"column_name": "ALL", "issue_type": "EMPTY_DATASET", "description": "Dataset has zero rows", "affected_rows": 0}]
        }

    total_rows = len(df)
    total_cells = max(total_rows * len(columns), 1)

    null_cells = int(df.isnull().sum().sum())
    missing_pct = round((null_cells / total_cells) * 100, 2)

    dup_rows = int(df.duplicated().sum())
    dup_pct = round((dup_rows / total_rows) * 100, 2)

    issues = []

    # Check duplicate rows issue
    if dup_rows > 0:
        issues.append({
            "column_name": "ROW_LEVEL",
            "issue_type": "DUPLICATE_ROWS",
            "description": f"Found {dup_rows} exact duplicate rows ({dup_pct}%)",
            "affected_rows": dup_rows
        })

    # Check high missingness per column
    for col in columns:
        if col in df:
            col_nulls = int(df[col].isnull().sum())
            if col_nulls > 0:
                col_missing_pct = round((col_nulls / total_rows) * 100, 2)
                if col_missing_pct > 20:
                    issues.append({
                        "column_name": col,
                        "issue_type": "HIGH_MISSINGNESS",
                        "description": f"Column '{col}' is missing {col_missing_pct}% of values",
                        "affected_rows": col_nulls
                    })

    invalid_cnt = 0
    # Check physiological outliers for mapped vitals
    if column_mappings:
        mapping_dict = {m["source_column"]: m["normalized_field"] for m in column_mappings if m.get("normalized_field")}
        for src_col, norm_field in mapping_dict.items():
            if src_col not in df:
                continue
            series = pd.to_numeric(df[src_col], errors="coerce")
            if norm_field == "spo2":
                outliers = int(((series < 30) | (series > 100)).sum())
                if outliers > 0:
                    invalid_cnt += outliers
                    issues.append({
                        "column_name": src_col,
                        "issue_type": "IMPOSSIBLE_PHYSIOLOGICAL_VALUE",
                        "description": f"SpO2 out of realistic physiological range (30-100%)",
                        "affected_rows": outliers
                    })
            elif norm_field == "heart_rate":
                outliers = int(((series < 20) | (series > 250)).sum())
                if outliers > 0:
                    invalid_cnt += outliers
                    issues.append({
                        "column_name": src_col,
                        "issue_type": "IMPOSSIBLE_PHYSIOLOGICAL_VALUE",
                        "description": f"Heart rate out of realistic range (20-250 bpm)",
                        "affected_rows": outliers
                    })

    invalid_pct = round((invalid_cnt / total_cells) * 100, 2)

    # Compute overall quality score out of 100
    deductions = (missing_pct * 0.4) + (dup_pct * 0.4) + (invalid_pct * 0.5)
    overall_score = round(max(0.0, 100.0 - deductions), 1)

    return {
        "overall_score": overall_score,
        "missing_values_pct": missing_pct,
        "duplicates_pct": dup_pct,
        "invalid_values_pct": invalid_pct,
        "summary": {
            "total_rows": total_rows,
            "total_columns": len(columns),
            "total_issues": len(issues),
        },
        "issues": issues,
    }
