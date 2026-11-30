import re
import pandas as pd
from difflib import SequenceMatcher

# ── ACRO/MEDICAL PRESERVATION SET ──────────────────────────────────────────────
MEDICAL_ACRONYMS = {
    "icu", "copd", "covid-19", "covid", "hiv", "aids", "er", "ed", "chf",
    "cad", "ckd", "esrd", "uti", "mi", "tia", "cva", "dvt", "pe", "ards",
    "gerd", "afib", "a-fib", "ptsd", "dm", "htn", "bp", "hr", "o2"
}

# ── COLUMN CANDIDATE TARGETS ──────────────────────────────────────────────────
COLUMN_CANDIDATES = {
    "patient_id": [
        "patient_id", "patientid", "patient_identifier", "patient_number",
        "patient_no", "patient_num", "subject_id", "person_id", "mrn",
        "chart_id", "patient", "pid", "id"
    ],
    "problem": [
        "diagnosis", "diagnosis_name", "disease", "condition", "medical_condition",
        "problem", "health_condition", "primary_diagnosis", "chief_complaint",
        "symptoms", "illness", "reason_for_visit", "clinical_problem", "icd_description"
    ],
    "age": [
        "age", "patient_age", "years", "anchor_age", "age_years", "age_yrs"
    ],
    "gender": [
        "gender", "sex", "patient_gender", "patient_sex"
    ],
    "severity": [
        "severity", "severity_score", "priority", "triage_level", "acuity",
        "urgency", "esi", "esi_level", "triage_score", "triage_priority"
    ],
    "date": [
        "date", "visit_date", "admission_date", "timestamp", "arrival_time",
        "arrival", "event_time", "admit_date", "admission_time", "check_in"
    ]
}


def _clean_column_name(col_name: str) -> str:
    """Normalize column header for robust matching."""
    s = str(col_name).strip().lower()
    # Replace spaces, hyphens, dots with underscores
    s = re.sub(r"[\s\-\.]+", "_", s)
    # Remove any non-alphanumeric except underscores
    s = re.sub(r"[^a-z0-9_]", "", s)
    return s.strip("_")


def normalize_problem(value) -> str:
    """
    Standardize diagnosis/problem value:
    - trim whitespace
    - collapse multiple spaces
    - normalize capitalization safely
    - convert null/empty to 'UNKNOWN / NOT PROVIDED'
    - strip edge punctuation
    """
    if value is None or pd.isna(value):
        return "UNKNOWN / NOT PROVIDED"

    s = str(value).strip()
    if not s or s.lower() in ("nan", "none", "null", "n/a", "na", "", "unknown"):
        return "UNKNOWN / NOT PROVIDED"

    # Strip edge punctuation like quotes, commas, periods
    s = re.sub(r"^[\"'\.,;\-]+|[\"'\.,;\-]+$", "", s).strip()
    # Collapse multiple whitespaces
    s = re.sub(r"\s+", " ", s)

    if not s:
        return "UNKNOWN / NOT PROVIDED"

    # Word-by-word capitalization with acronym preservation
    words = s.split(" ")
    normalized_words = []
    for w in words:
        # Check if word has surrounding brackets
        prefix = ""
        suffix = ""
        core = w
        if core.startswith("(") or core.startswith("["):
            prefix = core[0]
            core = core[1:]
        if core.endswith(")") or core.endswith("]"):
            suffix = core[-1]
            core = core[:-1]

        core_lower = core.lower()
        if core_lower in MEDICAL_ACRONYMS:
            norm_core = core.upper()
        elif len(core) <= 3 and core.isupper():
            norm_core = core
        else:
            norm_core = core.capitalize()

        normalized_words.append(f"{prefix}{norm_core}{suffix}")

    return " ".join(normalized_words)


def detect_dataset_columns(df: pd.DataFrame) -> dict:
    """
    Automatically detect key clinical columns without hardcoded assumptions.
    Returns a dict mapping role -> source column name or None.
    """
    detected = {
        "patient_id": None,
        "problem": None,
        "age": None,
        "gender": None,
        "severity": None,
        "date": None,
    }

    used_columns = set()
    cols = list(df.columns)

    # 1. Exact match against candidate synonyms
    for role, synonyms in COLUMN_CANDIDATES.items():
        for col in cols:
            if col in used_columns:
                continue
            clean_col = _clean_column_name(col)
            if clean_col in synonyms:
                detected[role] = col
                used_columns.add(col)
                break

    # 2. Fuzzy / Substring match for remaining undetected roles
    for role, synonyms in COLUMN_CANDIDATES.items():
        if detected[role] is not None:
            continue

        best_col = None
        best_score = 0.0

        for col in cols:
            if col in used_columns:
                continue
            clean_col = _clean_column_name(col)

            for syn in synonyms:
                # Substring containment
                if syn in clean_col or clean_col in syn:
                    score = 0.85
                else:
                    score = SequenceMatcher(None, clean_col, syn).ratio()

                if score > 0.75 and score > best_score:
                    best_score = score
                    best_col = col

        if best_col is not None:
            detected[role] = best_col
            used_columns.add(best_col)

    return detected


def group_by_problem(df: pd.DataFrame, patient_id_col: str | None, problem_col: str | None) -> list[dict]:
    """
    Groups the dataset by normalized medical problem and computes:
    - problem
    - unique_patient_count (distinct patients if patient_id present, else row count)
    - record_count
    - percentage
    Sorted descending by unique_patient_count, then record_count.
    """
    if not problem_col or problem_col not in df.columns:
        return []

    # Create temporary normalized problem column
    df_clean = df.copy()
    df_clean["_norm_problem"] = df_clean[problem_col].apply(normalize_problem)

    total_records = len(df_clean)
    has_patient_id = bool(patient_id_col and patient_id_col in df_clean.columns)

    total_unique_patients = (
        int(df_clean[patient_id_col].dropna().nunique())
        if has_patient_id
        else total_records
    )

    distribution = []

    grouped = df_clean.groupby("_norm_problem", observed=False)
    for problem_val, group in grouped:
        record_count = len(group)
        if has_patient_id:
            # Count distinct non-null patients for this problem
            u_patients = int(group[patient_id_col].dropna().nunique())
            # If all patient IDs are null in this group, fall back to record count
            if u_patients == 0 and record_count > 0:
                u_patients = record_count
        else:
            u_patients = record_count

        denominator = max(1, total_unique_patients if has_patient_id else total_records)
        percentage = round((u_patients / denominator) * 100, 1)

        distribution.append({
            "problem": str(problem_val),
            "unique_patient_count": u_patients,
            "record_count": record_count,
            "percentage": percentage,
        })

    # Sort descending by unique_patient_count, then record_count
    distribution.sort(key=lambda x: (x["unique_patient_count"], x["record_count"]), reverse=True)
    return distribution


def analyze_dataset(df: pd.DataFrame, content_bytes: bytes, filename: str) -> dict:
    """
    Comprehensive, dataset-agnostic dataset analysis calculation.
    """
    total_records = len(df)
    total_columns = len(df.columns)

    # Missing & duplicate stats
    missing_values = int(df.isnull().sum().sum())
    total_cells = max(1, total_records * total_columns)
    missing_percentage = round((missing_values / total_cells) * 100, 1)
    duplicate_records = int(df.duplicated().sum())

    # Detect key columns
    detected = detect_dataset_columns(df)

    # Unique patients calculation
    patient_col = detected.get("patient_id")
    if patient_col and patient_col in df.columns:
        unique_patients = int(df[patient_col].dropna().nunique())
    else:
        unique_patients = None

    # Problem distribution calculation
    problem_col = detected.get("problem")
    if problem_col and problem_col in df.columns:
        problem_distribution = group_by_problem(df, patient_col, problem_col)
        unique_problems = len(problem_distribution)
    else:
        problem_distribution = []
        unique_problems = None

    # Quality score out of 100
    deductions = (missing_percentage * 0.4) + ((duplicate_records / max(1, total_records) * 100) * 0.4)
    data_quality_pct = max(0.0, min(100.0, round(100.0 - deductions, 1)))

    return {
        "total_records": total_records,
        "unique_patients": unique_patients,
        "total_columns": total_columns,
        "unique_problems": unique_problems,
        "missing_values": missing_values,
        "missing_percentage": missing_percentage,
        "duplicate_records": duplicate_records,
        "data_quality_pct": data_quality_pct,
        "detected_columns": detected,
        "problem_distribution": problem_distribution,
    }
