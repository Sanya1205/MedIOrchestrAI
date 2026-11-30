import re

PII_COLUMN_PATTERNS = {
    "name": [r"name", r"full_name", r"first_name", r"last_name", r"patient_name", r"doctor_name", r"nurse_name"],
    "email": [r"email", r"e_mail", r"mail"],
    "phone": [r"phone", r"mobile", r"telephone", r"cell"],
    "ssn": [r"ssn", r"social_security", r"national_id", r"govt_id", r"aadhar"],
    "mrn": [r"mrn", r"medical_record", r"chart_number"],
    "dob": [r"dob", r"date_of_birth", r"birth_date", r"birthdate"],
    "address": [r"address", r"street", r"zip", r"zipcode", r"postal"],
}

SENSITIVE_VALUE_PATTERNS = {
    "email": re.compile(r"^[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+$"),
    "phone": re.compile(r"^\+?1?\d{9,15}$"),
    "ssn": re.compile(r"^\d{3}-?\d{2}-?\d{4}$"),
}


def scan_privacy(columns: list[str], sample_rows: list[dict]) -> dict:
    detected_issues: list[dict] = []
    risk_level = "SYNTHETIC"

    for col in columns:
        col_lower = col.strip().lower()
        matched_category = None

        for cat, patterns in PII_COLUMN_PATTERNS.items():
            if any(re.search(pat, col_lower) for pat in patterns):
                matched_category = cat
                break

        if not matched_category and sample_rows:
            sample_vals = [str(r.get(col, "")) for r in sample_rows[:20] if r.get(col) is not None]
            for cat, regex in SENSITIVE_VALUE_PATTERNS.items():
                if any(regex.match(v) for v in sample_vals):
                    matched_category = cat
                    break

        if matched_category:
            risk_level = "POTENTIALLY_SENSITIVE"
            detected_issues.append({
                "column": col,
                "category": matched_category,
                "risk": "Direct Identifier" if matched_category in ("name", "email", "phone", "ssn", "mrn") else "Quasi-Identifier",
                "recommendation": f"De-identify or mask column '{col}' before running public research analyses."
            })

    return {
        "classification": risk_level,
        "sensitive_columns_count": len(detected_issues),
        "issues": detected_issues,
    }
