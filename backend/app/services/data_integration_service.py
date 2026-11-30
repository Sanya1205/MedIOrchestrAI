"""CSV/Excel data integration.

Design mirrors the spec's 5-step wizard (Upload -> Detect Columns -> Map
Fields -> Validate -> Import) but implemented statelessly: the parsed rows
travel in the request/response bodies between steps rather than being
cached server-side keyed by an upload ID. That keeps this research
prototype simple (no temp-file cleanup, no upload-session expiry to get
wrong) at the cost of re-sending the row data on each wizard step, which is
fine at the row counts a CSV/Excel import realistically involves here.
"""
import io
import re
import pandas as pd

TARGET_FIELDS: dict[str, dict[str, dict]] = {
    "patients": {
        "age": {"required": True, "type": "int", "min": 0, "max": 130},
        "gender": {"required": True, "type": "str"},
        "department": {"required": False, "type": "str", "default": "GENERAL_WARD"},
        "arrival_mode": {"required": False, "type": "str", "default": "WALK_IN"},
        "heart_rate": {"required": False, "type": "int", "min": 20, "max": 250, "default": 80},
        "spo2": {"required": False, "type": "int", "min": 0, "max": 100, "default": 98},
        "systolic_bp": {"required": False, "type": "int", "min": 40, "max": 260, "default": 120},
        "diastolic_bp": {"required": False, "type": "int", "min": 20, "max": 180, "default": 80},
        "temperature": {"required": False, "type": "float", "min": 30.0, "max": 43.0, "default": 37.0},
        "emergency_status": {"required": False, "type": "bool", "default": False},
    },
    "doctors": {
        "display_name": {"required": True, "type": "str"},
        "specialty": {"required": True, "type": "str"},
        "max_workload": {"required": False, "type": "int", "min": 1, "max": 50, "default": 6},
        "shift_start": {"required": False, "type": "str", "default": "08:00"},
        "shift_end": {"required": False, "type": "str", "default": "20:00"},
    },
    "beds": {
        "department": {"required": True, "type": "str"},
        "bed_type": {"required": False, "type": "str", "default": "STANDARD"},
    },
    "resources": {
        "resource_type": {"required": True, "type": "str"},
        "total_quantity": {"required": True, "type": "int", "min": 0, "max": 100000},
        "critical_threshold": {"required": False, "type": "int", "min": 0, "max": 100000, "default": 5},
    },
}

# column-name -> target-field synonyms, used only to *suggest* a mapping;
# the person always confirms/adjusts it in the mapping step.
FIELD_SYNONYMS: dict[str, list[str]] = {
    "age": ["age", "patient_age", "years"],
    "gender": ["gender", "sex"],
    "department": ["department", "dept", "ward", "unit"],
    "arrival_mode": ["arrival_mode", "arrival", "mode_of_arrival"],
    "heart_rate": ["heart_rate", "hr", "pulse"],
    "spo2": ["spo2", "oxygen_saturation", "o2_sat", "sao2"],
    "systolic_bp": ["systolic_bp", "systolic", "bp_systolic", "sbp"],
    "diastolic_bp": ["diastolic_bp", "diastolic", "bp_diastolic", "dbp"],
    "temperature": ["temperature", "temp", "body_temp"],
    "emergency_status": ["emergency_status", "emergency", "is_emergency"],
    "display_name": ["display_name", "name", "doctor_name", "full_name"],
    "specialty": ["specialty", "speciality", "department_specialty"],
    "max_workload": ["max_workload", "capacity", "max_patients"],
    "shift_start": ["shift_start", "start_time", "shift_begin"],
    "shift_end": ["shift_end", "end_time", "shift_finish"],
    "bed_type": ["bed_type", "type", "room_type"],
    "resource_type": ["resource_type", "resource", "supply_type", "item"],
    "total_quantity": ["total_quantity", "quantity", "total", "stock"],
    "critical_threshold": ["critical_threshold", "threshold", "min_stock", "reorder_level"],
}


def _normalize(col: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", col.strip().lower()).strip("_")


def parse_upload(filename: str, content: bytes) -> tuple[list[str], list[dict]]:
    lower = filename.lower()
    if lower.endswith(".csv"):
        df = pd.read_csv(io.BytesIO(content))
    elif lower.endswith(".xlsx") or lower.endswith(".xls"):
        df = pd.read_excel(io.BytesIO(content))
    else:
        raise ValueError("Unsupported file type - upload a .csv or .xlsx file")

    df = df.where(pd.notnull(df), None)
    columns = [str(c) for c in df.columns]
    rows = df.to_dict(orient="records")
    return columns, rows


def suggest_mapping(entity_type: str, columns: list[str]) -> dict[str, str]:
    """Returns {source_column: target_field} for every column we can
    confidently guess. Unmapped columns are simply omitted - the person
    maps them manually (or leaves them out of the import) in the UI.
    """
    target_fields = TARGET_FIELDS.get(entity_type, {})
    normalized_cols = {_normalize(c): c for c in columns}

    mapping: dict[str, str] = {}
    for target_field in target_fields:
        synonyms = FIELD_SYNONYMS.get(target_field, [target_field])
        for syn in synonyms:
            if syn in normalized_cols:
                mapping[normalized_cols[syn]] = target_field
                break
    return mapping


def _coerce(value, field_type: str):
    if value is None or value == "":
        return None, None
    try:
        if field_type == "int":
            return int(float(value)), None
        if field_type == "float":
            return float(value), None
        if field_type == "bool":
            if isinstance(value, bool):
                return value, None
            s = str(value).strip().lower()
            if s in ("true", "1", "yes", "y"):
                return True, None
            if s in ("false", "0", "no", "n"):
                return False, None
            return None, f"'{value}' is not a recognizable true/false value"
        return str(value).strip(), None
    except (TypeError, ValueError):
        return None, f"'{value}' is not a valid {field_type}"


def validate_rows(entity_type: str, rows: list[dict], mapping: dict[str, str]) -> dict:
    if entity_type not in TARGET_FIELDS:
        raise ValueError(f"Unknown entity_type '{entity_type}'")

    field_specs = TARGET_FIELDS[entity_type]
    valid_rows: list[dict] = []
    invalid_rows: list[dict] = []
    warnings: list[str] = []

    mapped_targets = set(mapping.values())
    for field, spec in field_specs.items():
        if spec.get("required") and field not in mapped_targets:
            warnings.append(f"Required field '{field}' has no mapped column - every row will fail.")

    seen_signatures = set()
    for i, raw_row in enumerate(rows):
        errors: list[str] = []
        mapped: dict = {}

        for source_col, target_field in mapping.items():
            if target_field not in field_specs:
                continue
            spec = field_specs[target_field]
            raw_value = raw_row.get(source_col)
            coerced, err = _coerce(raw_value, spec["type"])
            if err:
                errors.append(f"{target_field}: {err}")
                continue
            if coerced is None:
                if spec.get("required"):
                    errors.append(f"{target_field}: required but empty")
                elif "default" in spec:
                    coerced = spec["default"]
            elif spec["type"] in ("int", "float"):
                if "min" in spec and coerced < spec["min"]:
                    errors.append(f"{target_field}: {coerced} is below minimum {spec['min']}")
                elif "max" in spec and coerced > spec["max"]:
                    errors.append(f"{target_field}: {coerced} is above maximum {spec['max']}")
            mapped[target_field] = coerced

        for field, spec in field_specs.items():
            if field not in mapped:
                if spec.get("required"):
                    errors.append(f"{field}: required but not mapped")
                elif "default" in spec:
                    mapped[field] = spec["default"]

        signature = tuple(sorted(mapped.items()))
        if signature in seen_signatures:
            errors.append("Exact duplicate of another row in this file")
        seen_signatures.add(signature)

        if errors:
            invalid_rows.append({"row_index": i, "errors": errors, "raw": raw_row})
        else:
            valid_rows.append(mapped)

    return {
        "valid_rows": valid_rows,
        "invalid_rows": invalid_rows,
        "warnings": warnings,
        "valid_count": len(valid_rows),
        "invalid_count": len(invalid_rows),
    }
