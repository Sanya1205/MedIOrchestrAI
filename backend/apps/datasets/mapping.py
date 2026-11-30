import re
from difflib import SequenceMatcher

TARGET_FIELD_DEFINITIONS = {
    # Patient fields
    "patient_id": {"synonyms": ["patient_id", "patientid", "patient_identifier", "subject_id", "person_id", "id", "pid"], "type": "string"},
    "age": {"synonyms": ["age", "patient_age", "years", "anchor_age"], "type": "number"},
    "gender": {"synonyms": ["gender", "sex"], "type": "string"},
    "department": {"synonyms": ["department", "dept", "ward", "unit", "clinic"], "type": "string"},
    "arrival_time": {"synonyms": ["arrival_time", "admission_time", "check_in", "encounter_start", "icu_intime", "arrival"], "type": "datetime"},
    "arrival_mode": {"synonyms": ["arrival_mode", "arrival", "mode_of_arrival", "transport"], "type": "string"},
    "severity": {"synonyms": ["severity", "severity_score", "triage_score", "esi_level", "acuity"], "type": "number"},
    "symptoms": {"synonyms": ["symptoms", "chief_complaint", "diagnosis", "conditions"], "type": "string"},
    "emergency_status": {"synonyms": ["emergency_status", "emergency", "is_emergency", "stat"], "type": "boolean"},

    # Vitals
    "heart_rate": {"synonyms": ["heart_rate", "hr", "pulse", "pulse_rate", "heartrate"], "type": "number"},
    "spo2": {"synonyms": ["spo2", "oxygen_saturation", "o2_sat", "oxygen_sat", "sao2"], "type": "number"},
    "systolic_bp": {"synonyms": ["systolic_bp", "systolic", "bp_systolic", "sbp"], "type": "number"},
    "diastolic_bp": {"synonyms": ["diastolic_bp", "diastolic", "bp_diastolic", "dbp"], "type": "number"},
    "temperature": {"synonyms": ["temperature", "temp", "body_temp"], "type": "number"},

    # Doctor fields
    "doctor_id": {"synonyms": ["doctor_id", "physician_id", "provider_id", "doc_id"], "type": "string"},
    "doctor_name": {"synonyms": ["doctor_name", "physician_name", "display_name", "name", "full_name"], "type": "string"},
    "specialty": {"synonyms": ["specialty", "specialization", "department_specialty"], "type": "string"},
    "doctor_workload": {"synonyms": ["doctor_workload", "workload", "current_patients"], "type": "number"},
    "doctor_max_workload": {"synonyms": ["doctor_max_workload", "max_workload", "capacity"], "type": "number"},

    # Bed fields
    "bed_id": {"synonyms": ["bed_id", "bed_number", "room_id", "bed_code"], "type": "string"},
    "bed_department": {"synonyms": ["bed_department", "bed_dept", "ward_name"], "type": "string"},
    "ward": {"synonyms": ["ward", "wing", "block"], "type": "string"},
    "bed_type": {"synonyms": ["bed_type", "type", "icu_beds", "bed_capacity"], "type": "string"},
    "bed_status": {"synonyms": ["bed_status", "status", "availability"], "type": "string"},

    # Resource fields
    "resource_id": {"synonyms": ["resource_id", "item_id"], "type": "string"},
    "resource_type": {"synonyms": ["resource_type", "resource", "resource_name", "inventory_item", "item"], "type": "string"},
    "total_quantity": {"synonyms": ["total_quantity", "total", "quantity", "stock"], "type": "number"},
    "available_quantity": {"synonyms": ["available_quantity", "available", "icu_available", "in_stock"], "type": "number"},
    "consumed_quantity": {"synonyms": ["consumed_quantity", "used", "consumed"], "type": "number"},
    "critical_threshold": {"synonyms": ["critical_threshold", "threshold", "reorder_level", "min_stock"], "type": "number"},

    # Event fields
    "event_timestamp": {"synonyms": ["timestamp", "event_time", "event_date"], "type": "datetime"},
    "event_type": {"synonyms": ["event_type", "event"], "type": "string"},
}


def _normalize_str(s: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", s.strip().lower()).strip("_")


def map_columns(columns: list[str], sample_rows: list[dict] = None) -> list[dict]:
    mappings = []
    used_targets = set()

    for col in columns:
        col_norm = _normalize_str(col)
        best_target = None
        best_confidence = 0.0
        best_method = "unmapped"

        for target_field, defn in TARGET_FIELD_DEFINITIONS.items():
            if target_field in used_targets:
                continue

            synonyms = defn["synonyms"]
            # 1. Exact match
            if col_norm in synonyms or col_norm == target_field:
                best_target = target_field
                best_confidence = 0.99
                best_method = "exact"
                break

            # 2. Fuzzy match against synonyms
            for syn in synonyms:
                ratio = SequenceMatcher(None, col_norm, syn).ratio()
                if ratio > 0.8 and ratio > best_confidence:
                    best_target = target_field
                    best_confidence = round(ratio, 2)
                    best_method = "fuzzy"

        if best_target and best_confidence >= 0.7:
            used_targets.add(best_target)
            mappings.append({
                "source_column": col,
                "normalized_field": best_target,
                "confidence": best_confidence,
                "mapping_method": best_method,
                "approved": best_confidence >= 0.9,
            })
        else:
            mappings.append({
                "source_column": col,
                "normalized_field": "",
                "confidence": 0.0,
                "mapping_method": "unmapped",
                "approved": False,
            })

    return mappings
