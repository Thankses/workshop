"""Allow registrations without a phone number.

Revision ID: c8f2a14b9e01
Revises: b4c8e91a2d70
Create Date: 2026-12-17
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "c8f2a14b9e01"
down_revision: str | None = "b4c8e91a2d70"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.alter_column("registrations", "phone_e164", existing_type=sa.Text(), nullable=True)


def downgrade() -> None:
    op.alter_column("registrations", "phone_e164", existing_type=sa.Text(), nullable=False)
