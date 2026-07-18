"""initial schema

Revision ID: 0001_initial
Revises:
Create Date: 2026-07-17
"""
from alembic import op
import sqlalchemy as sa

revision = "0001_initial"
down_revision = None
branch_labels = None
depends_on = None


def upgrade():
    op.create_table("users", sa.Column("id", sa.String(length=36), primary_key=True), sa.Column("email", sa.String(length=320), nullable=False), sa.Column("password_hash", sa.String(length=255), nullable=False), sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False))
    op.create_index("ix_users_email", "users", ["email"], unique=True)
    op.create_table("risk_assessments", sa.Column("id", sa.String(length=36), primary_key=True), sa.Column("user_id", sa.String(length=36), sa.ForeignKey("users.id"), nullable=True), sa.Column("drugs", sa.JSON(), nullable=False), sa.Column("outcome", sa.String(length=200), nullable=False), sa.Column("risk_score", sa.Float(), nullable=False), sa.Column("severity_score", sa.Float(), nullable=False), sa.Column("confidence_score", sa.Float(), nullable=False), sa.Column("metrics", sa.JSON(), nullable=False), sa.Column("explanation", sa.Text(), nullable=False), sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False))
    op.create_index("ix_risk_assessments_user_id", "risk_assessments", ["user_id"])
    op.create_index("ix_risk_assessments_outcome", "risk_assessments", ["outcome"])


def downgrade():
    op.drop_index("ix_risk_assessments_outcome", table_name="risk_assessments")
    op.drop_index("ix_risk_assessments_user_id", table_name="risk_assessments")
    op.drop_table("risk_assessments")
    op.drop_index("ix_users_email", table_name="users")
    op.drop_table("users")
