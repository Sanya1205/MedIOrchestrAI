import enum
import uuid
from datetime import datetime, timezone

from sqlalchemy import (
    String, Integer, Float, Boolean, ForeignKey, DateTime, JSON, Enum, UniqueConstraint, Index
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.session import Base
from app.db.types import GUID, new_uuid


def utcnow():
    return datetime.now(timezone.utc)


class HospitalStatus(str, enum.Enum):
    ACTIVE = "ACTIVE"
    SUSPENDED = "SUSPENDED"


class UserStatus(str, enum.Enum):
    ACTIVE = "ACTIVE"
    DISABLED = "DISABLED"


class MembershipRole(str, enum.Enum):
    HOSPITAL_ADMIN = "HOSPITAL_ADMIN"
    OPERATIONS_MANAGER = "OPERATIONS_MANAGER"
    RESEARCHER = "RESEARCHER"
    CLINICAL_REVIEWER = "CLINICAL_REVIEWER"
    DATA_MANAGER = "DATA_MANAGER"
    VIEWER = "VIEWER"


class MembershipStatus(str, enum.Enum):
    ACTIVE = "ACTIVE"
    PENDING = "PENDING"
    REVOKED = "REVOKED"


class Hospital(Base):
    __tablename__ = "hospitals"

    id: Mapped[uuid.UUID] = mapped_column(GUID(), primary_key=True, default=new_uuid)
    public_hospital_code: Mapped[str] = mapped_column(String(32), unique=True, index=True)
    name: Mapped[str] = mapped_column(String(255))
    hospital_type: Mapped[str] = mapped_column(String(64), default="Multi-Speciality")
    registration_number: Mapped[str] = mapped_column(String(64), default="")
    official_email: Mapped[str] = mapped_column(String(255), default="")
    phone: Mapped[str] = mapped_column(String(64), default="")
    country: Mapped[str] = mapped_column(String(64), default="")
    state: Mapped[str] = mapped_column(String(64), default="")
    city: Mapped[str] = mapped_column(String(64), default="")
    address: Mapped[str] = mapped_column(String(255), default="")
    timezone: Mapped[str] = mapped_column(String(64), default="UTC")
    total_beds: Mapped[int] = mapped_column(Integer, default=0)
    icu_beds: Mapped[int] = mapped_column(Integer, default=0)
    emergency_beds: Mapped[int] = mapped_column(Integer, default=0)
    status: Mapped[HospitalStatus] = mapped_column(Enum(HospitalStatus), default=HospitalStatus.ACTIVE)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)

    memberships: Mapped[list["HospitalMembership"]] = relationship(back_populates="hospital")


class User(Base):
    __tablename__ = "users"

    id: Mapped[uuid.UUID] = mapped_column(GUID(), primary_key=True, default=new_uuid)
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True)
    password_hash: Mapped[str] = mapped_column(String(255))
    full_name: Mapped[str] = mapped_column(String(255))
    phone: Mapped[str] = mapped_column(String(64), default="")
    job_title: Mapped[str] = mapped_column(String(128), default="")
    department: Mapped[str] = mapped_column(String(128), default="")
    employee_id: Mapped[str] = mapped_column(String(64), default="")
    status: Mapped[UserStatus] = mapped_column(Enum(UserStatus), default=UserStatus.ACTIVE)
    last_login_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)

    memberships: Mapped[list["HospitalMembership"]] = relationship(back_populates="user")


class HospitalMembership(Base):
    __tablename__ = "hospital_memberships"
    __table_args__ = (UniqueConstraint("hospital_id", "user_id", name="uq_membership_hospital_user"),)

    id: Mapped[uuid.UUID] = mapped_column(GUID(), primary_key=True, default=new_uuid)
    hospital_id: Mapped[uuid.UUID] = mapped_column(GUID(), ForeignKey("hospitals.id"), index=True)
    user_id: Mapped[uuid.UUID] = mapped_column(GUID(), ForeignKey("users.id"), index=True)
    role: Mapped[MembershipRole] = mapped_column(Enum(MembershipRole))
    membership_status: Mapped[MembershipStatus] = mapped_column(Enum(MembershipStatus), default=MembershipStatus.ACTIVE)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    hospital: Mapped["Hospital"] = relationship(back_populates="memberships")
    user: Mapped["User"] = relationship(back_populates="memberships")


class RefreshToken(Base):
    __tablename__ = "refresh_tokens"

    id: Mapped[uuid.UUID] = mapped_column(GUID(), primary_key=True, default=new_uuid)
    user_id: Mapped[uuid.UUID] = mapped_column(GUID(), ForeignKey("users.id"), index=True)
    token_hash: Mapped[str] = mapped_column(String(255), unique=True, index=True)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    revoked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class PasswordResetToken(Base):
    __tablename__ = "password_reset_tokens"

    id: Mapped[uuid.UUID] = mapped_column(GUID(), primary_key=True, default=new_uuid)
    user_id: Mapped[uuid.UUID] = mapped_column(GUID(), ForeignKey("users.id"), index=True)
    token_hash: Mapped[str] = mapped_column(String(255), unique=True, index=True)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    used_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class Doctor(Base):
    __tablename__ = "doctors"

    id: Mapped[uuid.UUID] = mapped_column(GUID(), primary_key=True, default=new_uuid)
    hospital_id: Mapped[uuid.UUID] = mapped_column(GUID(), ForeignKey("hospitals.id"), index=True)
    public_doctor_code: Mapped[str] = mapped_column(String(32))
    display_name: Mapped[str] = mapped_column(String(255))
    specialty: Mapped[str] = mapped_column(String(128))
    availability: Mapped[str] = mapped_column(String(32), default="AVAILABLE")  # AVAILABLE/BUSY/OFF_SHIFT
    workload: Mapped[int] = mapped_column(Integer, default=0)
    max_workload: Mapped[int] = mapped_column(Integer, default=6)
    shift_start: Mapped[str] = mapped_column(String(8), default="08:00")
    shift_end: Mapped[str] = mapped_column(String(8), default="20:00")


class Bed(Base):
    __tablename__ = "beds"

    id: Mapped[uuid.UUID] = mapped_column(GUID(), primary_key=True, default=new_uuid)
    hospital_id: Mapped[uuid.UUID] = mapped_column(GUID(), ForeignKey("hospitals.id"), index=True)
    public_bed_code: Mapped[str] = mapped_column(String(32))
    department: Mapped[str] = mapped_column(String(64))  # ICU / EMERGENCY / GENERAL_WARD / ISOLATION
    bed_type: Mapped[str] = mapped_column(String(64), default="STANDARD")
    status: Mapped[str] = mapped_column(String(32), default="AVAILABLE", index=True)  # AVAILABLE/OCCUPIED/RESERVED/MAINTENANCE
    reserved_patient_id: Mapped[uuid.UUID | None] = mapped_column(GUID(), nullable=True)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)


class Resource(Base):
    __tablename__ = "resources"

    id: Mapped[uuid.UUID] = mapped_column(GUID(), primary_key=True, default=new_uuid)
    hospital_id: Mapped[uuid.UUID] = mapped_column(GUID(), ForeignKey("hospitals.id"), index=True)
    resource_type: Mapped[str] = mapped_column(String(64))  # OXYGEN / VENTILATOR / MONITOR / MEDICINE
    total_quantity: Mapped[int] = mapped_column(Integer, default=0)
    available_quantity: Mapped[int] = mapped_column(Integer, default=0)
    critical_threshold: Mapped[int] = mapped_column(Integer, default=5)
    status: Mapped[str] = mapped_column(String(32), default="NOMINAL")  # NOMINAL/WARNING/CRITICAL


class Patient(Base):
    __tablename__ = "patients"

    id: Mapped[uuid.UUID] = mapped_column(GUID(), primary_key=True, default=new_uuid)
    hospital_id: Mapped[uuid.UUID] = mapped_column(GUID(), ForeignKey("hospitals.id"), index=True)
    public_patient_code: Mapped[str] = mapped_column(String(32))
    age: Mapped[int] = mapped_column(Integer)
    gender: Mapped[str] = mapped_column(String(16))
    arrival_mode: Mapped[str] = mapped_column(String(32), default="WALK_IN")
    department: Mapped[str] = mapped_column(String(64), default="EMERGENCY")
    heart_rate: Mapped[int] = mapped_column(Integer, default=80)
    spo2: Mapped[int] = mapped_column(Integer, default=98)
    systolic_bp: Mapped[int] = mapped_column(Integer, default=120)
    diastolic_bp: Mapped[int] = mapped_column(Integer, default=80)
    temperature: Mapped[float] = mapped_column(Float, default=37.0)
    symptoms: Mapped[list] = mapped_column(JSON, default=list)
    emergency_status: Mapped[bool] = mapped_column(Boolean, default=False)
    severity_score: Mapped[float | None] = mapped_column(Float, nullable=True)
    priority: Mapped[str | None] = mapped_column(String(16), nullable=True, index=True)  # P1/P2/P3/P4
    status: Mapped[str] = mapped_column(String(32), default="WAITING", index=True)  # WAITING/TRIAGED/ADMITTED/DISCHARGED
    assigned_bed_id: Mapped[uuid.UUID | None] = mapped_column(GUID(), nullable=True)
    assigned_doctor_id: Mapped[uuid.UUID | None] = mapped_column(GUID(), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, index=True)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)


class AgentDecision(Base):
    __tablename__ = "agent_decisions"

    id: Mapped[uuid.UUID] = mapped_column(GUID(), primary_key=True, default=new_uuid)
    hospital_id: Mapped[uuid.UUID] = mapped_column(GUID(), ForeignKey("hospitals.id"), index=True)
    patient_id: Mapped[uuid.UUID] = mapped_column(GUID(), ForeignKey("patients.id"), index=True)
    agent_type: Mapped[str] = mapped_column(String(32))  # TRIAGE/BED/DOCTOR/RESOURCE/COORDINATOR
    input_snapshot: Mapped[dict] = mapped_column(JSON, default=dict)
    proposed_action: Mapped[dict] = mapped_column(JSON, default=dict)
    reasons: Mapped[list] = mapped_column(JSON, default=list)
    confidence: Mapped[float] = mapped_column(Float, default=0.0)
    status: Mapped[str] = mapped_column(String(32), default="PROPOSED")  # PROPOSED/APPROVED/BLOCKED/OVERRIDDEN
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, index=True)


class Conflict(Base):
    __tablename__ = "conflicts"

    id: Mapped[uuid.UUID] = mapped_column(GUID(), primary_key=True, default=new_uuid)
    hospital_id: Mapped[uuid.UUID] = mapped_column(GUID(), ForeignKey("hospitals.id"), index=True)
    conflict_type: Mapped[str] = mapped_column(String(32))  # BED_CONTENTION/DOCTOR_CONTENTION/RESOURCE_CONTENTION
    resource_id: Mapped[uuid.UUID | None] = mapped_column(GUID(), nullable=True)
    competing_requests: Mapped[list] = mapped_column(JSON, default=list)
    resolution: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    status: Mapped[str] = mapped_column(String(32), default="ACTIVE", index=True)  # ACTIVE/RESOLVED/ESCALATED
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    resolved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class SafetyRule(Base):
    __tablename__ = "safety_rules"

    id: Mapped[uuid.UUID] = mapped_column(GUID(), primary_key=True, default=new_uuid)
    hospital_id: Mapped[uuid.UUID | None] = mapped_column(GUID(), ForeignKey("hospitals.id"), nullable=True, index=True)
    rule_code: Mapped[str] = mapped_column(String(32), unique=True)
    name: Mapped[str] = mapped_column(String(255))
    category: Mapped[str] = mapped_column(String(32))  # RESOURCE/CLINICAL/AI_MODEL/ETHICS
    condition_json: Mapped[dict] = mapped_column(JSON, default=dict)
    action_json: Mapped[dict] = mapped_column(JSON, default=dict)
    protected: Mapped[bool] = mapped_column(Boolean, default=True)
    active: Mapped[bool] = mapped_column(Boolean, default=True)
    version: Mapped[int] = mapped_column(Integer, default=1)
    trigger_count: Mapped[int] = mapped_column(Integer, default=0)


class SafetyEvent(Base):
    __tablename__ = "safety_events"

    id: Mapped[uuid.UUID] = mapped_column(GUID(), primary_key=True, default=new_uuid)
    hospital_id: Mapped[uuid.UUID] = mapped_column(GUID(), ForeignKey("hospitals.id"), index=True)
    patient_id: Mapped[uuid.UUID | None] = mapped_column(GUID(), nullable=True)
    decision_id: Mapped[uuid.UUID | None] = mapped_column(GUID(), nullable=True)
    rule_id: Mapped[uuid.UUID | None] = mapped_column(GUID(), ForeignKey("safety_rules.id"), nullable=True)
    proposed_action: Mapped[dict] = mapped_column(JSON, default=dict)
    final_action: Mapped[dict] = mapped_column(JSON, default=dict)
    event_type: Mapped[str] = mapped_column(String(32))  # PASSED/BLOCKED/OVERRIDDEN
    reason: Mapped[str] = mapped_column(String(500), default="")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, index=True)


class AuditLog(Base):
    __tablename__ = "audit_logs"

    id: Mapped[uuid.UUID] = mapped_column(GUID(), primary_key=True, default=new_uuid)
    hospital_id: Mapped[uuid.UUID | None] = mapped_column(GUID(), nullable=True, index=True)
    user_id: Mapped[uuid.UUID | None] = mapped_column(GUID(), nullable=True)
    action: Mapped[str] = mapped_column(String(128))
    entity_type: Mapped[str] = mapped_column(String(64))
    entity_id: Mapped[str] = mapped_column(String(64), default="")
    log_metadata: Mapped[dict] = mapped_column(JSON, default=dict)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, index=True)


class XAIExplanation(Base):
    __tablename__ = "xai_explanations"

    id: Mapped[uuid.UUID] = mapped_column(GUID(), primary_key=True, default=new_uuid)
    hospital_id: Mapped[uuid.UUID] = mapped_column(GUID(), ForeignKey("hospitals.id"), index=True)
    patient_id: Mapped[uuid.UUID] = mapped_column(GUID(), ForeignKey("patients.id"), index=True)
    decision_id: Mapped[uuid.UUID] = mapped_column(GUID(), ForeignKey("agent_decisions.id"), index=True, unique=True)
    method: Mapped[str] = mapped_column(String(32), default="RULE_BASED_FACTORS")
    feature_contributions: Mapped[list] = mapped_column(JSON, default=list)
    natural_language_summary: Mapped[str] = mapped_column(String, default="")
    model_version: Mapped[str] = mapped_column(String(64), default="prototype-v1")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, index=True)


class RLPolicy(Base):
    __tablename__ = "rl_policies"

    id: Mapped[uuid.UUID] = mapped_column(GUID(), primary_key=True, default=new_uuid)
    hospital_id: Mapped[uuid.UUID] = mapped_column(GUID(), ForeignKey("hospitals.id"), unique=True, index=True)
    q_table: Mapped[dict] = mapped_column(JSON, default=dict)
    episodes_trained: Mapped[int] = mapped_column(Integer, default=0)
    total_transitions: Mapped[int] = mapped_column(Integer, default=0)
    reward_history: Mapped[list] = mapped_column(JSON, default=list)  # total reward per training episode
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)


class RLTransition(Base):
    __tablename__ = "rl_transitions"

    id: Mapped[uuid.UUID] = mapped_column(GUID(), primary_key=True, default=new_uuid)
    hospital_id: Mapped[uuid.UUID] = mapped_column(GUID(), ForeignKey("hospitals.id"), index=True)
    episode: Mapped[int] = mapped_column(Integer)
    step: Mapped[int] = mapped_column(Integer)
    state: Mapped[str] = mapped_column(String(64))
    action: Mapped[str] = mapped_column(String(64))
    reward: Mapped[float] = mapped_column(Float)
    next_state: Mapped[str] = mapped_column(String(64))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, index=True)
