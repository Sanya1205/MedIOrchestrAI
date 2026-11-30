"""initial schema

Revision ID: 0001
Revises:
Create Date: 2026-07-05
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = "0001"
down_revision = None
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "hospitals",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("public_hospital_code", sa.String(32), unique=True, index=True),
        sa.Column("name", sa.String(255)),
        sa.Column("hospital_type", sa.String(64)),
        sa.Column("registration_number", sa.String(64)),
        sa.Column("official_email", sa.String(255)),
        sa.Column("phone", sa.String(64)),
        sa.Column("country", sa.String(64)),
        sa.Column("state", sa.String(64)),
        sa.Column("city", sa.String(64)),
        sa.Column("address", sa.String(255)),
        sa.Column("timezone", sa.String(64)),
        sa.Column("total_beds", sa.Integer),
        sa.Column("icu_beds", sa.Integer),
        sa.Column("emergency_beds", sa.Integer),
        sa.Column("status", sa.String(16)),
        sa.Column("created_at", sa.DateTime(timezone=True)),
        sa.Column("updated_at", sa.DateTime(timezone=True)),
    )

    op.create_table(
        "users",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("email", sa.String(255), unique=True, index=True),
        sa.Column("password_hash", sa.String(255)),
        sa.Column("full_name", sa.String(255)),
        sa.Column("phone", sa.String(64)),
        sa.Column("job_title", sa.String(128)),
        sa.Column("department", sa.String(128)),
        sa.Column("employee_id", sa.String(64)),
        sa.Column("status", sa.String(16)),
        sa.Column("last_login_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True)),
        sa.Column("updated_at", sa.DateTime(timezone=True)),
    )

    op.create_table(
        "hospital_memberships",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("hospital_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("hospitals.id"), index=True),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.id"), index=True),
        sa.Column("role", sa.String(32)),
        sa.Column("membership_status", sa.String(16)),
        sa.Column("created_at", sa.DateTime(timezone=True)),
        sa.UniqueConstraint("hospital_id", "user_id", name="uq_membership_hospital_user"),
    )

    op.create_table(
        "refresh_tokens",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.id"), index=True),
        sa.Column("token_hash", sa.String(255), unique=True, index=True),
        sa.Column("expires_at", sa.DateTime(timezone=True)),
        sa.Column("revoked_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True)),
    )

    op.create_table(
        "doctors",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("hospital_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("hospitals.id"), index=True),
        sa.Column("public_doctor_code", sa.String(32)),
        sa.Column("display_name", sa.String(255)),
        sa.Column("specialty", sa.String(128)),
        sa.Column("availability", sa.String(32)),
        sa.Column("workload", sa.Integer),
        sa.Column("max_workload", sa.Integer),
        sa.Column("shift_start", sa.String(8)),
        sa.Column("shift_end", sa.String(8)),
    )

    op.create_table(
        "beds",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("hospital_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("hospitals.id"), index=True),
        sa.Column("public_bed_code", sa.String(32)),
        sa.Column("department", sa.String(64)),
        sa.Column("bed_type", sa.String(64)),
        sa.Column("status", sa.String(32), index=True),
        sa.Column("reserved_patient_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("updated_at", sa.DateTime(timezone=True)),
    )

    op.create_table(
        "resources",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("hospital_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("hospitals.id"), index=True),
        sa.Column("resource_type", sa.String(64)),
        sa.Column("total_quantity", sa.Integer),
        sa.Column("available_quantity", sa.Integer),
        sa.Column("critical_threshold", sa.Integer),
        sa.Column("status", sa.String(32)),
    )

    op.create_table(
        "patients",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("hospital_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("hospitals.id"), index=True),
        sa.Column("public_patient_code", sa.String(32)),
        sa.Column("age", sa.Integer),
        sa.Column("gender", sa.String(16)),
        sa.Column("arrival_mode", sa.String(32)),
        sa.Column("department", sa.String(64)),
        sa.Column("heart_rate", sa.Integer),
        sa.Column("spo2", sa.Integer),
        sa.Column("systolic_bp", sa.Integer),
        sa.Column("diastolic_bp", sa.Integer),
        sa.Column("temperature", sa.Float),
        sa.Column("symptoms", postgresql.JSONB),
        sa.Column("emergency_status", sa.Boolean),
        sa.Column("severity_score", sa.Float, nullable=True),
        sa.Column("priority", sa.String(16), nullable=True, index=True),
        sa.Column("status", sa.String(32), index=True),
        sa.Column("assigned_bed_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("assigned_doctor_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), index=True),
        sa.Column("updated_at", sa.DateTime(timezone=True)),
    )

    op.create_table(
        "agent_decisions",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("hospital_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("hospitals.id"), index=True),
        sa.Column("patient_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("patients.id"), index=True),
        sa.Column("agent_type", sa.String(32)),
        sa.Column("input_snapshot", postgresql.JSONB),
        sa.Column("proposed_action", postgresql.JSONB),
        sa.Column("reasons", postgresql.JSONB),
        sa.Column("confidence", sa.Float),
        sa.Column("status", sa.String(32)),
        sa.Column("created_at", sa.DateTime(timezone=True), index=True),
    )

    op.create_table(
        "conflicts",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("hospital_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("hospitals.id"), index=True),
        sa.Column("conflict_type", sa.String(32)),
        sa.Column("resource_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("competing_requests", postgresql.JSONB),
        sa.Column("resolution", postgresql.JSONB, nullable=True),
        sa.Column("status", sa.String(32), index=True),
        sa.Column("created_at", sa.DateTime(timezone=True)),
        sa.Column("resolved_at", sa.DateTime(timezone=True), nullable=True),
    )

    op.create_table(
        "safety_rules",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("hospital_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("hospitals.id"), nullable=True, index=True),
        sa.Column("rule_code", sa.String(32), unique=True),
        sa.Column("name", sa.String(255)),
        sa.Column("category", sa.String(32)),
        sa.Column("condition_json", postgresql.JSONB),
        sa.Column("action_json", postgresql.JSONB),
        sa.Column("protected", sa.Boolean),
        sa.Column("active", sa.Boolean),
        sa.Column("version", sa.Integer),
        sa.Column("trigger_count", sa.Integer),
    )

    op.create_table(
        "safety_events",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("hospital_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("hospitals.id"), index=True),
        sa.Column("patient_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("decision_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("rule_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("safety_rules.id"), nullable=True),
        sa.Column("proposed_action", postgresql.JSONB),
        sa.Column("final_action", postgresql.JSONB),
        sa.Column("event_type", sa.String(32)),
        sa.Column("reason", sa.String(500)),
        sa.Column("created_at", sa.DateTime(timezone=True), index=True),
    )

    op.create_table(
        "audit_logs",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("hospital_id", postgresql.UUID(as_uuid=True), nullable=True, index=True),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("action", sa.String(128)),
        sa.Column("entity_type", sa.String(64)),
        sa.Column("entity_id", sa.String(64)),
        sa.Column("log_metadata", postgresql.JSONB),
        sa.Column("created_at", sa.DateTime(timezone=True), index=True),
    )


def downgrade():
    for table in [
        "audit_logs", "safety_events", "safety_rules", "conflicts", "agent_decisions",
        "patients", "resources", "beds", "doctors", "refresh_tokens",
        "hospital_memberships", "users", "hospitals",
    ]:
        op.drop_table(table)
