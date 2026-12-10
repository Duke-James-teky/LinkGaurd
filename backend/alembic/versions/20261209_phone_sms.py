"""Add verified phone numbers and SMS security-alert consent.

Revision ID: 20261209_phone_sms
Revises: 20261209_media
"""
from __future__ import annotations

from alembic import op
import sqlalchemy as sa

revision = "20261209_phone_sms"
down_revision = "20261209_media"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("profiles", sa.Column("phone_number", sa.String(length=16), nullable=True))
    op.add_column("profiles", sa.Column("phone_verified_at", sa.DateTime(), nullable=True))
    op.add_column(
        "profiles",
        sa.Column("sms_security_alerts", sa.Boolean(), nullable=False, server_default=sa.false()),
    )
    # Use a batch rebuild so the migration works on SQLite in local
    # development and on PostgreSQL in hosted environments.
    with op.batch_alter_table("profiles") as batch_op:
        batch_op.alter_column(
            "sms_security_alerts",
            existing_type=sa.Boolean(),
            existing_nullable=False,
            server_default=None,
        )

    op.create_table(
        "phone_verification_tokens",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("user_id", sa.String(length=36), nullable=False),
        sa.Column("phone_number", sa.String(length=16), nullable=False),
        sa.Column("token_hash", sa.String(length=64), nullable=False),
        sa.Column("attempts", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("expires_at", sa.DateTime(), nullable=False),
        sa.Column("used_at", sa.DateTime(), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id", name="pk_phone_verification_tokens"),
    )
    op.create_index(
        "ix_phone_verification_tokens_user_id",
        "phone_verification_tokens",
        ["user_id"],
        unique=False,
    )
    op.create_index(
        "ix_phone_verification_tokens_phone_number",
        "phone_verification_tokens",
        ["phone_number"],
        unique=False,
    )
    op.create_index(
        "ix_phone_verification_tokens_token_hash",
        "phone_verification_tokens",
        ["token_hash"],
        unique=True,
    )


def downgrade() -> None:
    op.drop_index("ix_phone_verification_tokens_token_hash", table_name="phone_verification_tokens")
    op.drop_index("ix_phone_verification_tokens_phone_number", table_name="phone_verification_tokens")
    op.drop_index("ix_phone_verification_tokens_user_id", table_name="phone_verification_tokens")
    op.drop_table("phone_verification_tokens")
    op.drop_column("profiles", "sms_security_alerts")
    op.drop_column("profiles", "phone_verified_at")
    op.drop_column("profiles", "phone_number")
