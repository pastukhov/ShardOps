"""v0.3 repository and workspace foundations

Revision ID: 20260404_01
Revises: 20260402_01
Create Date: 2026-04-04
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql


revision = "20260404_01"
down_revision = "20260402_01"
branch_labels = None
depends_on = None


REPOSITORY_STATUS = postgresql.ENUM(
    "pending",
    "ready",
    "error",
    "archived",
    name="repository_status",
    create_type=False,
)
WORKSPACE_STATUS = postgresql.ENUM(
    "pending",
    "ready",
    "active",
    "completed",
    "cleanup_pending",
    "cleaned",
    name="workspace_status",
    create_type=False,
)
WORKSPACE_RETENTION_POLICY = postgresql.ENUM(
    "delete_on_completion",
    "retain_until_cleanup",
    "retain",
    name="workspace_retention_policy",
    create_type=False,
)
WORKSPACE_CLEANUP_STATE = postgresql.ENUM(
    "none",
    "requested",
    "in_progress",
    "completed",
    "failed",
    name="workspace_cleanup_state",
    create_type=False,
)


def upgrade() -> None:
    bind = op.get_bind()
    REPOSITORY_STATUS.create(bind, checkfirst=True)
    WORKSPACE_STATUS.create(bind, checkfirst=True)
    WORKSPACE_RETENTION_POLICY.create(bind, checkfirst=True)
    WORKSPACE_CLEANUP_STATE.create(bind, checkfirst=True)

    op.create_table(
        "repositories",
        sa.Column("project_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("name", sa.String(length=255), nullable=False),
        sa.Column("provider_type", sa.String(length=64), nullable=False, server_default=sa.text("'local'")),
        sa.Column("remote_url", sa.String(length=1024), nullable=False),
        sa.Column("default_branch", sa.String(length=255), nullable=False, server_default=sa.text("'main'")),
        sa.Column(
            "auth_mode_metadata",
            postgresql.JSONB(astext_type=sa.Text()),
            nullable=False,
            server_default=sa.text("'{}'::jsonb"),
        ),
        sa.Column("local_cache_path", sa.String(length=1024), nullable=True),
        sa.Column("status", REPOSITORY_STATUS, nullable=False, server_default=sa.text("'pending'")),
        sa.Column("last_accessed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
        sa.ForeignKeyConstraint(["project_id"], ["projects.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_repositories_project_id"), "repositories", ["project_id"], unique=False)
    op.create_index(op.f("ix_repositories_status"), "repositories", ["status"], unique=False)
    op.create_index("ix_repositories_project_status", "repositories", ["project_id", "status"], unique=False)
    op.create_index("ix_repositories_project_name", "repositories", ["project_id", "name"], unique=False)

    op.create_table(
        "workspaces",
        sa.Column("run_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("repository_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("path", sa.String(length=1024), nullable=False),
        sa.Column("base_revision", sa.String(length=255), nullable=True),
        sa.Column("branch_name", sa.String(length=255), nullable=True),
        sa.Column("status", WORKSPACE_STATUS, nullable=False, server_default=sa.text("'pending'")),
        sa.Column("last_used_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column(
            "retention_policy",
            WORKSPACE_RETENTION_POLICY,
            nullable=False,
            server_default=sa.text("'delete_on_completion'"),
        ),
        sa.Column(
            "cleanup_state",
            WORKSPACE_CLEANUP_STATE,
            nullable=False,
            server_default=sa.text("'none'"),
        ),
        sa.Column("cleanup_requested_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("cleanup_completed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("metadata_summary", sa.Text(), nullable=True),
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
        sa.ForeignKeyConstraint(["repository_id"], ["repositories.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["run_id"], ["task_runs.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("run_id", name="uq_workspaces_run_id"),
    )
    op.create_index(op.f("ix_workspaces_repository_id"), "workspaces", ["repository_id"], unique=False)
    op.create_index(op.f("ix_workspaces_run_id"), "workspaces", ["run_id"], unique=False)
    op.create_index(op.f("ix_workspaces_status"), "workspaces", ["status"], unique=False)
    op.create_index("ix_workspaces_repository_status", "workspaces", ["repository_id", "status"], unique=False)
    op.create_index("ix_workspaces_run_status", "workspaces", ["run_id", "status"], unique=False)


def downgrade() -> None:
    op.drop_index("ix_workspaces_run_status", table_name="workspaces")
    op.drop_index("ix_workspaces_repository_status", table_name="workspaces")
    op.drop_index(op.f("ix_workspaces_status"), table_name="workspaces")
    op.drop_index(op.f("ix_workspaces_run_id"), table_name="workspaces")
    op.drop_index(op.f("ix_workspaces_repository_id"), table_name="workspaces")
    op.drop_table("workspaces")

    op.drop_index("ix_repositories_project_name", table_name="repositories")
    op.drop_index("ix_repositories_project_status", table_name="repositories")
    op.drop_index(op.f("ix_repositories_status"), table_name="repositories")
    op.drop_index(op.f("ix_repositories_project_id"), table_name="repositories")
    op.drop_table("repositories")

    bind = op.get_bind()
    WORKSPACE_CLEANUP_STATE.drop(bind, checkfirst=True)
    WORKSPACE_RETENTION_POLICY.drop(bind, checkfirst=True)
    WORKSPACE_STATUS.drop(bind, checkfirst=True)
    REPOSITORY_STATUS.drop(bind, checkfirst=True)
