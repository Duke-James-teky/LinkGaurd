"""Record legal document acceptance.

Revision ID: 20261209_legal
Revises: 20261209_learning
"""
from __future__ import annotations

from alembic import op
import sqlalchemy as sa

revision = "20261209_legal"
down_revision = "20261209_learning"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "legal_acceptances",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("user_id", sa.String(length=36), nullable=False),
        sa.Column("document", sa.String(length=20), nullable=False),
        sa.Column("version", sa.String(length=20), nullable=False),
        sa.Column("accepted_at", sa.DateTime(), nullable=False),
        sa.Column("source", sa.String(length=20), nullable=False, server_default="registration"),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("user_id", "document", "version", name="uq_legal_acceptance"),
    )
    op.create_index("ix_legal_acceptances_user_id", "legal_acceptances", ["user_id"], unique=False)


def downgrade() -> None:
    op.drop_index("ix_legal_acceptances_user_id", table_name="legal_acceptances")
    op.drop_table("legal_acceptances")
