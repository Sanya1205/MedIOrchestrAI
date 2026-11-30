"""add xai_explanations

Revision ID: 0003
Revises: 0002
Create Date: 2026-07-09
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = "0003"
down_revision = "0002"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "xai_explanations",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("hospital_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("hospitals.id"), index=True),
        sa.Column("patient_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("patients.id"), index=True),
        sa.Column("decision_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("agent_decisions.id"), unique=True, index=True),
        sa.Column("method", sa.String(32)),
        sa.Column("feature_contributions", sa.JSON()),
        sa.Column("natural_language_summary", sa.String()),
        sa.Column("model_version", sa.String(64)),
        sa.Column("created_at", sa.DateTime(timezone=True)),
    )


def downgrade():
    op.drop_table("xai_explanations")
