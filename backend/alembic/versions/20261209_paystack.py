"""Add Paystack provider details and idempotent webhook receipts.

Revision ID: 20261209_paystack
Revises: 1706e40e88d8
"""
from __future__ import annotations

from alembic import op
import sqlalchemy as sa

revision = "20261209_paystack"
down_revision = "1706e40e88d8"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Preserve existing manually verified OPay rows as historic records.
    op.add_column(
        "payments",
        sa.Column("provider", sa.String(length=30), nullable=False, server_default="opay_manual"),
    )
    op.add_column("payments", sa.Column("authorization_url", sa.Text(), nullable=True))
    op.add_column("payments", sa.Column("access_code", sa.String(length=120), nullable=True))
    op.add_column("payments", sa.Column("provider_transaction_id", sa.String(length=80), nullable=True))
    op.add_column("payments", sa.Column("provider_status", sa.String(length=40), nullable=True))
    op.add_column("payments", sa.Column("gateway_response", sa.Text(), nullable=True))

    op.create_table(
        "payment_webhook_events",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("provider", sa.String(length=30), nullable=False, server_default="paystack"),
        sa.Column("external_event_id", sa.String(length=160), nullable=False),
        sa.Column("event_type", sa.String(length=80), nullable=False),
        sa.Column("reference", sa.String(length=120), nullable=True),
        sa.Column("processed_at", sa.DateTime(), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.PrimaryKeyConstraint("id", name="pk_payment_webhook_events"),
        sa.UniqueConstraint("external_event_id", name="uq_payment_webhook_events_external_event_id"),
    )
    op.create_index(
        "ix_payment_webhook_events_reference",
        "payment_webhook_events",
        ["reference"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index("ix_payment_webhook_events_reference", table_name="payment_webhook_events")
    op.drop_table("payment_webhook_events")
    op.drop_column("payments", "gateway_response")
    op.drop_column("payments", "provider_status")
    op.drop_column("payments", "provider_transaction_id")
    op.drop_column("payments", "access_code")
    op.drop_column("payments", "authorization_url")
    op.drop_column("payments", "provider")
