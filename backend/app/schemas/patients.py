import uuid
from datetime import datetime
from pydantic import BaseModel, Field


class PatientCreateRequest(BaseModel):
    age: int = Field(ge=0, le=130)
    gender: str
    arrival_mode: str = "WALK_IN"
    department: str = "EMERGENCY"
    heart_rate: int = Field(default=80, ge=0, le=300)
    spo2: int = Field(default=98, ge=0, le=100)
    systolic_bp: int = Field(default=120, ge=0, le=300)
    diastolic_bp: int = Field(default=80, ge=0, le=200)
    temperature: float = Field(default=37.0, ge=25.0, le=45.0)
    symptoms: list[str] = []
    emergency_status: bool = False


class AgentDecisionOut(BaseModel):
    id: uuid.UUID
    agent_type: str
    proposed_action: dict
    reasons: list
    confidence: float
    status: str
    created_at: datetime

    class Config:
        from_attributes = True


class PatientOut(BaseModel):
    id: uuid.UUID
    public_patient_code: str
    age: int
    gender: str
    department: str
    heart_rate: int
    spo2: int
    systolic_bp: int
    diastolic_bp: int
    temperature: float
    symptoms: list
    emergency_status: bool
    severity_score: float | None
    priority: str | None
    status: str
    assigned_bed_id: uuid.UUID | None
    assigned_doctor_id: uuid.UUID | None
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class PatientAssessmentOut(BaseModel):
    patient: PatientOut
    decisions: list[AgentDecisionOut]
    conflicts: list[dict]
    safety_events: list[dict]
