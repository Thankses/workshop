"""Allow refund_due registration status.

Revision ID: b4c8e91a2d70
Revises: 7a39f26137be
Create Date: 2026-12-17
"""

from collections.abc import Sequence

from alembic import op

revision: str = "b4c8e91a2d70"
down_revision: str | None = "7a39f26137be"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.execute("ALTER TABLE registrations DROP CONSTRAINT ck_registrations_status")
    op.execute(
        "ALTER TABLE registrations ADD CONSTRAINT ck_registrations_status "
        "CHECK (status IN ('pending', 'paid', 'failed', 'expired', 'refunded', "
        "'cancelled', 'refund_due'))"
    )


def downgrade() -> None:
    op.execute("ALTER TABLE registrations DROP CONSTRAINT ck_registrations_status")
    op.execute(
        "ALTER TABLE registrations ADD CONSTRAINT ck_registrations_status "
        "CHECK (status IN ('pending', 'paid', 'failed', 'expired', 'refunded', "
        "'cancelled'))"
    )
