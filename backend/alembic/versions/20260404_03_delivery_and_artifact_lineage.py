"""v0.3 delivery model and artifact lineage

Revision ID: 20260404_03
Revises: 20260404_02
Create Date: 2026-04-04
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql


revision = "20260404_03"
down_revision = "20260404_02"
branch_labels = None
depends_on = None


DELIVERY_TYPE = postgresql.ENUM(
    "branch_only",
    "commit_created",
    "pr_ready",
    "mr_ready",
    name="delivery_type",
    create_type=False,
)
DELIVERY_STATUS = postgresql.ENUM(
    "pending",
    "prepared",
    "reviewed",
    "approved",
    "rejected",
    name="delivery_status",
    create_type=False,
)


def upgrade() -> None:
    bind = op.get_bind()
    DELIVERY_TYPE.create(bind, checkfirst=True)
    DELIVERY_STATUS.create(bind, checkfirst=True)

    op.create_table(
        "deliveries",
        sa.Column("run_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("repository_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("branch_name", sa.String(length=255), nullable=False),
        sa.Column("commit_sha", sa.String(length=255), nullable=True),
        sa.Column("delivery_type", DELIVERY_TYPE, nullable=False, server_default=sa.text("'branch_only'")),
        sa.Column("status", DELIVERY_STATUS, nullable=False, server_default=sa.text("'pending'")),
        sa.Column("target_ref", sa.String(length=255), nullable=True),
        sa.Column("summary", sa.Text(), nullable=True),
        sa.Column(
            "changed_files_summary",
            postgresql.JSONB(astext_type=sa.Text()),
            nullable=False,
            server_default=sa.text("'{}'::jsonb"),
        ),
        sa.Column("review_notes", sa.Text(), nullable=True),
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
    )
    op.create_index(op.f("ix_deliveries_run_id"), "deliveries", ["run_id"], unique=False)
    op.create_index(op.f("ix_deliveries_repository_id"), "deliveries", ["repository_id"], unique=False)
    op.create_index(op.f("ix_deliveries_status"), "deliveries", ["status"], unique=False)
    op.create_index("ix_deliveries_run_status", "deliveries", ["run_id", "status"], unique=False)
    op.create_index(
        "ix_deliveries_repository_status",
        "deliveries",
        ["repository_id", "status"],
        unique=False,
    )

    op.add_column("artifacts", sa.Column("project_id", postgresql.UUID(as_uuid=True), nullable=True))
    op.add_column("artifacts", sa.Column("goal_id", postgresql.UUID(as_uuid=True), nullable=True))
    op.add_column("artifacts", sa.Column("repository_id", postgresql.UUID(as_uuid=True), nullable=True))
    op.add_column("artifacts", sa.Column("workspace_id", postgresql.UUID(as_uuid=True), nullable=True))
    op.add_column("artifacts", sa.Column("delivery_id", postgresql.UUID(as_uuid=True), nullable=True))
    op.create_index(op.f("ix_artifacts_project_id"), "artifacts", ["project_id"], unique=False)
    op.create_index(op.f("ix_artifacts_goal_id"), "artifacts", ["goal_id"], unique=False)
    op.create_index(op.f("ix_artifacts_repository_id"), "artifacts", ["repository_id"], unique=False)
    op.create_index(op.f("ix_artifacts_workspace_id"), "artifacts", ["workspace_id"], unique=False)
    op.create_index(op.f("ix_artifacts_delivery_id"), "artifacts", ["delivery_id"], unique=False)
    op.create_foreign_key(
        "fk_artifacts_project_id_projects",
        "artifacts",
        "projects",
        ["project_id"],
        ["id"],
        ondelete="SET NULL",
    )
    op.create_foreign_key(
        "fk_artifacts_goal_id_goals",
        "artifacts",
        "goals",
        ["goal_id"],
        ["id"],
        ondelete="SET NULL",
    )
    op.create_foreign_key(
        "fk_artifacts_repository_id_repositories",
        "artifacts",
        "repositories",
        ["repository_id"],
        ["id"],
        ondelete="SET NULL",
    )
    op.create_foreign_key(
        "fk_artifacts_workspace_id_workspaces",
        "artifacts",
        "workspaces",
        ["workspace_id"],
        ["id"],
        ondelete="SET NULL",
    )
    op.create_foreign_key(
        "fk_artifacts_delivery_id_deliveries",
        "artifacts",
        "deliveries",
        ["delivery_id"],
        ["id"],
        ondelete="SET NULL",
    )

    op.execute(
        """
        UPDATE artifacts AS a
        SET project_id = t.project_id,
            goal_id = t.goal_id
        FROM tasks AS t
        WHERE a.task_id = t.id
        """
    )


def downgrade() -> None:
    op.drop_constraint("fk_artifacts_delivery_id_deliveries", "artifacts", type_="foreignkey")
    op.drop_constraint("fk_artifacts_workspace_id_workspaces", "artifacts", type_="foreignkey")
    op.drop_constraint("fk_artifacts_repository_id_repositories", "artifacts", type_="foreignkey")
    op.drop_constraint("fk_artifacts_goal_id_goals", "artifacts", type_="foreignkey")
    op.drop_constraint("fk_artifacts_project_id_projects", "artifacts", type_="foreignkey")
    op.drop_index(op.f("ix_artifacts_delivery_id"), table_name="artifacts")
    op.drop_index(op.f("ix_artifacts_workspace_id"), table_name="artifacts")
    op.drop_index(op.f("ix_artifacts_repository_id"), table_name="artifacts")
    op.drop_index(op.f("ix_artifacts_goal_id"), table_name="artifacts")
    op.drop_index(op.f("ix_artifacts_project_id"), table_name="artifacts")
    op.drop_column("artifacts", "delivery_id")
    op.drop_column("artifacts", "workspace_id")
    op.drop_column("artifacts", "repository_id")
    op.drop_column("artifacts", "goal_id")
    op.drop_column("artifacts", "project_id")

    op.drop_index("ix_deliveries_repository_status", table_name="deliveries")
    op.drop_index("ix_deliveries_run_status", table_name="deliveries")
    op.drop_index(op.f("ix_deliveries_status"), table_name="deliveries")
    op.drop_index(op.f("ix_deliveries_repository_id"), table_name="deliveries")
    op.drop_index(op.f("ix_deliveries_run_id"), table_name="deliveries")
    op.drop_table("deliveries")

    bind = op.get_bind()
    DELIVERY_STATUS.drop(bind, checkfirst=True)
    DELIVERY_TYPE.drop(bind, checkfirst=True)
