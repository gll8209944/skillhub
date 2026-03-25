"""Add index on download_logs.downloaded_at for trend aggregation (SH-19).

Revision ID: b1c2d3e4f5a6
Revises: 904dbdb50639
Create Date: 2026-03-23
"""

from __future__ import annotations

from alembic import op

# revision identifiers, used by Alembic.
revision = "b1c2d3e4f5a6"
down_revision = "904dbdb50639"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_index(
        "ix_download_logs_downloaded_at",
        "download_logs",
        ["downloaded_at"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index("ix_download_logs_downloaded_at", table_name="download_logs")
