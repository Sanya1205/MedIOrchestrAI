import random
import string
from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.models import Patient, Doctor, Bed, Resource
from app.api.deps import get_auth_context, AuthContext, require_roles
from app.services import data_integration_service as svc

router = APIRouter(prefix="/api/integrations", tags=["integrations"])

ENTITY_TYPES = ("patients", "doctors", "beds", "resources")


@router.get("/schema")
def get_target_schema():
    """The field spec every entity_type validates against - lets the
    frontend render mapping/requirement hints without hardcoding them."""
    return svc.TARGET_FIELDS


@router.post("/upload")
async def upload_file(
    entity_type: str = Form(...),
    file: UploadFile = File(...),
    ctx: AuthContext = Depends(require_roles("HOSPITAL_ADMIN", "DATA_MANAGER")),
):
    if entity_type not in ENTITY_TYPES:
        raise HTTPException(status_code=422, detail=f"entity_type must be one of {ENTITY_TYPES}")

    content = await file.read()
    if len(content) > 5 * 1024 * 1024:
        raise HTTPException(status_code=413, detail="File too large (5MB limit for this prototype)")

    try:
        columns, rows = svc.parse_upload(file.filename or "", content)
    except ValueError as e:
        raise HTTPException(status_code=422, detail=str(e))
    except Exception:
        raise HTTPException(status_code=422, detail="Couldn't parse this file - check it's a valid CSV/XLSX")

    if not rows:
        raise HTTPException(status_code=422, detail="File has no data rows")

    suggested_mapping = svc.suggest_mapping(entity_type, columns)

    return {
        "entity_type": entity_type,
        "columns": columns,
        "row_count": len(rows),
        "sample_rows": rows[:5],
        "rows": rows,
        "suggested_mapping": suggested_mapping,
        "target_fields": svc.TARGET_FIELDS[entity_type],
    }


class ValidateRequest(BaseModel):
    entity_type: str
    rows: list[dict]
    mapping: dict[str, str]


@router.post("/validate")
def validate_rows(
    payload: ValidateRequest,
    ctx: AuthContext = Depends(require_roles("HOSPITAL_ADMIN", "DATA_MANAGER")),
):
    if payload.entity_type not in ENTITY_TYPES:
        raise HTTPException(status_code=422, detail=f"entity_type must be one of {ENTITY_TYPES}")
    return svc.validate_rows(payload.entity_type, payload.rows, payload.mapping)


class ImportRequest(BaseModel):
    entity_type: str
    rows: list[dict]  # already-validated, already-mapped rows (i.e. valid_rows from /validate)


@router.post("/import")
def import_rows(
    payload: ImportRequest,
    db: Session = Depends(get_db),
    ctx: AuthContext = Depends(require_roles("HOSPITAL_ADMIN", "DATA_MANAGER")),
):
    if payload.entity_type not in ENTITY_TYPES:
        raise HTTPException(status_code=422, detail=f"entity_type must be one of {ENTITY_TYPES}")
    if not payload.rows:
        raise HTTPException(status_code=422, detail="No rows to import")

    created = 0
    try:
        if payload.entity_type == "patients":
            for row in payload.rows:
                db.add(Patient(
                    hospital_id=ctx.hospital_id,
                    public_patient_code=_new_patient_code(),
                    age=row["age"], gender=row["gender"],
                    department=row.get("department") or "GENERAL_WARD",
                    arrival_mode=row.get("arrival_mode") or "WALK_IN",
                    heart_rate=row.get("heart_rate", 80), spo2=row.get("spo2", 98),
                    systolic_bp=row.get("systolic_bp", 120), diastolic_bp=row.get("diastolic_bp", 80),
                    temperature=row.get("temperature", 37.0),
                    emergency_status=row.get("emergency_status", False),
                    symptoms=[],
                ))
                created += 1

        elif payload.entity_type == "doctors":
            count = db.query(Doctor).filter(Doctor.hospital_id == ctx.hospital_id).count()
            for row in payload.rows:
                count += 1
                db.add(Doctor(
                    hospital_id=ctx.hospital_id, public_doctor_code=f"DOC-{count:03d}",
                    display_name=row["display_name"], specialty=row["specialty"],
                    max_workload=row.get("max_workload", 6),
                    shift_start=row.get("shift_start", "08:00"), shift_end=row.get("shift_end", "20:00"),
                ))
                created += 1

        elif payload.entity_type == "beds":
            count = db.query(Bed).filter(Bed.hospital_id == ctx.hospital_id).count()
            for row in payload.rows:
                count += 1
                db.add(Bed(
                    hospital_id=ctx.hospital_id, public_bed_code=f"BED-{count:04d}",
                    department=row["department"], bed_type=row.get("bed_type", "STANDARD"),
                ))
                created += 1

        elif payload.entity_type == "resources":
            for row in payload.rows:
                total = row["total_quantity"]
                db.add(Resource(
                    hospital_id=ctx.hospital_id, resource_type=row["resource_type"],
                    total_quantity=total, available_quantity=total,
                    critical_threshold=row.get("critical_threshold", 5), status="NOMINAL",
                ))
                created += 1

        db.commit()
    except Exception:
        db.rollback()
        raise HTTPException(status_code=500, detail="Import failed partway through - no rows were saved")

    return {"entity_type": payload.entity_type, "created": created}


def _new_patient_code() -> str:
    return "PX-" + "".join(random.choices(string.digits, k=4))
