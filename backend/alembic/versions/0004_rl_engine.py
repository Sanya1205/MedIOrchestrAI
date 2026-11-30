"""add rl_policies and rl_transitions

Revision ID: 0004
Revises: 0003
Create Date: 2026-07-10
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = "0004"
down_revision = "0003"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "rl_policies",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("hospital_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("hospitals.id"), unique=True, index=True),
        sa.Column("q_table", sa.JSON()),
        sa.Column("episodes_trained", sa.Integer()),
        sa.Column("total_transitions", sa.Integer()),
        sa.Column("reward_history", sa.JSON()),
        sa.Column("updated_at", sa.DateTime(timezone=True)),
    )
    op.create_table(
        "rl_transitions",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("hospital_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("hospitals.id"), index=True),
        sa.Column("episode", sa.Integer()),
        sa.Column("step", sa.Integer()),
        sa.Column("state", sa.String(64)),
        sa.Column("action", sa.String(64)),
        sa.Column("reward", sa.Float()),
        sa.Column("next_state", sa.String(64)),
        sa.Column("created_at", sa.DateTime(timezone=True), index=True),
    )


def downgrade():
    op.drop_table("rl_transitions")
    op.drop_table("rl_policies")
