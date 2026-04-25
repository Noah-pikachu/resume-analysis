"""add position to candidates

Revision ID: 8f0a1c2d3e4b
Revises: 6d3ab1bff120
Create Date: 2026-04-24
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision = "8f0a1c2d3e4b"
down_revision = "6d3ab1bff120"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("candidates", sa.Column("position", sa.String(length=255), nullable=True))


def downgrade() -> None:
    op.drop_column("candidates", "position")
