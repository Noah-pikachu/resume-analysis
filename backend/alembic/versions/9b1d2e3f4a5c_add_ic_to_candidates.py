"""add ic to candidates

Revision ID: 9b1d2e3f4a5c
Revises: 8f0a1c2d3e4b
Create Date: 2026-04-24
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "9b1d2e3f4a5c"
down_revision = "8f0a1c2d3e4b"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("candidates", sa.Column("ic", sa.String(length=20), nullable=True))


def downgrade() -> None:
    op.drop_column("candidates", "ic")
