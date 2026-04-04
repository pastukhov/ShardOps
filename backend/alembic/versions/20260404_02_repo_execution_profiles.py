"""v0.3 execution profiles and artifact types

Revision ID: 20260404_02
Revises: 20260404_01
Create Date: 2026-04-04
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql


revision = "20260404_02"
down_revision = "20260404_01"
branch_labels = None
depends_on = None


EXECUTION_PROFILE = postgresql.ENUM(
    "read_only_analysis",
    "repo_modify",
    "repo_modify_and_commit",
    "delivery_prepare",
    name="execution_profile",
    create_type=False,
)


def upgrade() -> None:
    bind = op.get_bind()
    EXECUTION_PROFILE.create(bind, checkfirst=True)
    for value in (
        "changed_files_json",
        "commit_metadata_json",
        "delivery_manifest",
        "workspace_snapshot_metadata",
    ):
        op.execute(sa.text(f"ALTER TYPE artifact_type ADD VALUE IF NOT EXISTS '{value}'"))
    op.add_column(
        "task_runs",
        sa.Column(
            "execution_profile",
            EXECUTION_PROFILE,
            nullable=False,
            server_default=sa.text("'read_only_analysis'"),
        ),
    )


def downgrade() -> None:
    op.drop_column("task_runs", "execution_profile")
    bind = op.get_bind()
    EXECUTION_PROFILE.drop(bind, checkfirst=True)
