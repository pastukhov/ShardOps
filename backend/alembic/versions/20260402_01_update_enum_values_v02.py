"""v0.2 domain model foundations

Revision ID: 20260402_01
Revises: 20260313_0002_post_mvp_runtime
Create Date: 2026-04-02
"""

from __future__ import annotations

import uuid

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql


revision = "20260402_01"
down_revision = "20260313_0002"
branch_labels = None
depends_on = None


GOAL_STATUS_V02 = postgresql.ENUM(
    "new",
    "planning",
    "active",
    "paused",
    "done",
    "failed",
    "cancelled",
    name="goal_status_v02",
)
TASK_STATUS_V02 = postgresql.ENUM(
    "new",
    "planned",
    "ready",
    "running",
    "blocked",
    "failed",
    "done",
    "cancelled",
    name="task_status_v02",
)
TASK_RUN_STATUS_V02 = postgresql.ENUM(
    "pending",
    "running",
    "succeeded",
    "failed",
    "cancelled",
    name="task_run_status_v02",
)
STEP_RUN_STATUS_V02 = postgresql.ENUM(
    "running",
    "succeeded",
    "failed",
    "cancelled",
    name="step_run_status_v02",
)
ARTIFACT_TYPE_V02 = postgresql.ENUM(
    "text",
    "file",
    "link",
    "json",
    "report",
    "patch",
    "other",
    "report_markdown",
    "structured_json",
    "log_bundle",
    "patch_diff",
    "generated_file",
    name="artifact_type_v02",
)
AGENT_STATUS = postgresql.ENUM(
    "online",
    "offline",
    "busy",
    name="agent_status",
    create_type=False,
)
AGENT_TYPE = postgresql.ENUM(
    "planner",
    "executor",
    "reviewer",
    "generalist",
    name="agent_type",
    create_type=False,
)


def _drop_index_if_exists(name: str, table_name: str) -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    indexes = {index["name"] for index in inspector.get_indexes(table_name)}
    if name in indexes:
        op.drop_index(name, table_name=table_name)
def upgrade() -> None:
    bind = op.get_bind()
    GOAL_STATUS_V02.create(bind, checkfirst=True)
    TASK_STATUS_V02.create(bind, checkfirst=True)
    TASK_RUN_STATUS_V02.create(bind, checkfirst=True)
    STEP_RUN_STATUS_V02.create(bind, checkfirst=True)
    ARTIFACT_TYPE_V02.create(bind, checkfirst=True)
    AGENT_STATUS.create(bind, checkfirst=True)
    AGENT_TYPE.create(bind, checkfirst=True)

    op.execute(
        """
        ALTER TABLE goals
        ALTER COLUMN status TYPE goal_status_v02
        USING (
          CASE status::text
            WHEN 'canceled' THEN 'cancelled'
            ELSE status::text
          END
        )::goal_status_v02
        """
    )
    op.execute("DROP TYPE goal_status")
    op.execute("ALTER TYPE goal_status_v02 RENAME TO goal_status")

    op.execute(
        """
        ALTER TABLE tasks
        ALTER COLUMN status TYPE task_status_v02
        USING (
          CASE status::text
            WHEN 'draft' THEN 'new'
            WHEN 'review' THEN 'blocked'
            WHEN 'canceled' THEN 'cancelled'
            ELSE status::text
          END
        )::task_status_v02
        """
    )
    op.execute("DROP TYPE task_status")
    op.execute("ALTER TYPE task_status_v02 RENAME TO task_status")

    op.execute(
        """
        ALTER TABLE task_runs
        ALTER COLUMN status TYPE task_run_status_v02
        USING (
          CASE status::text
            WHEN 'done' THEN 'succeeded'
            WHEN 'blocked' THEN 'failed'
            WHEN 'review' THEN 'failed'
            WHEN 'canceled' THEN 'cancelled'
            ELSE status::text
          END
        )::task_run_status_v02
        """
    )
    op.execute("DROP TYPE task_run_status")
    op.execute("ALTER TYPE task_run_status_v02 RENAME TO task_run_status")

    op.execute(
        """
        ALTER TABLE step_runs
        ALTER COLUMN status TYPE step_run_status_v02
        USING (
          CASE status::text
            WHEN 'success' THEN 'succeeded'
            WHEN 'partial' THEN 'failed'
            WHEN 'blocked' THEN 'failed'
            WHEN 'review' THEN 'failed'
            ELSE status::text
          END
        )::step_run_status_v02
        """
    )
    op.execute("DROP TYPE step_run_status")
    op.execute("ALTER TYPE step_run_status_v02 RENAME TO step_run_status")

    op.execute(
        """
        ALTER TABLE artifacts
        ALTER COLUMN artifact_type TYPE artifact_type_v02
        USING artifact_type::text::artifact_type_v02
        """
    )
    op.execute("DROP TYPE artifact_type")
    op.execute("ALTER TYPE artifact_type_v02 RENAME TO artifact_type")

    op.create_table(
        "projects",
        sa.Column("name", sa.String(length=255), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column(
            "settings",
            postgresql.JSONB(astext_type=sa.Text()),
            nullable=False,
            server_default=sa.text("'{}'::jsonb"),
        ),
        sa.Column(
            "id",
            postgresql.UUID(as_uuid=True),
            primary_key=True,
            nullable=False,
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "metadata_json",
            postgresql.JSONB(astext_type=sa.Text()),
            nullable=False,
            server_default=sa.text("'{}'::jsonb"),
        ),
    )

    op.create_table(
        "agents",
        sa.Column("name", sa.String(length=255), nullable=False),
        sa.Column("agent_type", AGENT_TYPE, nullable=False),
        sa.Column(
            "status",
            AGENT_STATUS,
            nullable=False,
            server_default=sa.text("'offline'"),
        ),
        sa.Column(
            "capabilities",
            postgresql.JSONB(astext_type=sa.Text()),
            nullable=False,
            server_default=sa.text("'{}'::jsonb"),
        ),
        sa.Column("last_seen_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column(
            "id",
            postgresql.UUID(as_uuid=True),
            primary_key=True,
            nullable=False,
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
    )

    default_project_id = uuid.uuid4()
    op.execute(
        sa.text(
            """
            INSERT INTO projects (id, name, description, settings, metadata_json)
            VALUES (
              :project_id,
              :name,
              :description,
              CAST(:settings AS jsonb),
              CAST(:metadata AS jsonb)
            )
            """
        ).bindparams(
            project_id=default_project_id,
            name="Default Project",
            description="Compatibility container for pre-v0.2 goals and tasks.",
            settings='{"system_managed": true}',
            metadata="{}",
        )
    )

    op.add_column("goals", sa.Column("project_id", postgresql.UUID(as_uuid=True), nullable=True))
    op.execute(
        sa.text(
            "UPDATE goals SET project_id = :project_id WHERE project_id IS NULL"
        ).bindparams(project_id=default_project_id)
    )
    op.alter_column("goals", "project_id", nullable=False)
    op.create_foreign_key(
        "fk_goals_project_id_projects",
        "goals",
        "projects",
        ["project_id"],
        ["id"],
        ondelete="CASCADE",
    )
    op.create_index("ix_goals_project_id", "goals", ["project_id"])

    op.add_column("tasks", sa.Column("project_id", postgresql.UUID(as_uuid=True), nullable=True))
    op.add_column("tasks", sa.Column("acceptance_criteria", sa.Text(), nullable=True))
    op.add_column("tasks", sa.Column("execution_summary", sa.Text(), nullable=True))
    op.add_column("tasks", sa.Column("assigned_agent_id", postgresql.UUID(as_uuid=True), nullable=True))
    op.execute(
        """
        UPDATE tasks
        SET project_id = goals.project_id
        FROM goals
        WHERE tasks.goal_id = goals.id
          AND tasks.project_id IS NULL
        """
    )
    op.execute(
        sa.text(
            "UPDATE tasks SET project_id = :project_id WHERE project_id IS NULL"
        ).bindparams(project_id=default_project_id)
    )
    op.alter_column("tasks", "project_id", nullable=False)
    op.create_foreign_key(
        "fk_tasks_project_id_projects",
        "tasks",
        "projects",
        ["project_id"],
        ["id"],
        ondelete="CASCADE",
    )
    op.create_foreign_key(
        "fk_tasks_assigned_agent_id_agents",
        "tasks",
        "agents",
        ["assigned_agent_id"],
        ["id"],
        ondelete="SET NULL",
    )
    op.create_index("ix_tasks_project_id", "tasks", ["project_id"])
    op.create_index("ix_tasks_assigned_agent_id", "tasks", ["assigned_agent_id"])
    op.drop_column("tasks", "assignee_agent")

    op.add_column("task_runs", sa.Column("agent_id", postgresql.UUID(as_uuid=True), nullable=True))
    op.add_column(
        "task_runs",
        sa.Column(
            "input_payload",
            postgresql.JSONB(astext_type=sa.Text()),
            nullable=False,
            server_default=sa.text("'{}'::jsonb"),
        ),
    )
    op.add_column("task_runs", sa.Column("exit_summary", sa.Text(), nullable=True))
    op.add_column("task_runs", sa.Column("error_summary", sa.Text(), nullable=True))
    op.create_foreign_key(
        "fk_task_runs_agent_id_agents",
        "task_runs",
        "agents",
        ["agent_id"],
        ["id"],
        ondelete="SET NULL",
    )
    op.create_index("ix_task_runs_agent_id", "task_runs", ["agent_id"])

    op.add_column("artifacts", sa.Column("run_id", postgresql.UUID(as_uuid=True), nullable=True))
    op.add_column("artifacts", sa.Column("mime_type", sa.String(length=255), nullable=True))
    op.add_column("artifacts", sa.Column("size", sa.Integer(), nullable=True))
    op.create_foreign_key(
        "fk_artifacts_run_id_task_runs",
        "artifacts",
        "task_runs",
        ["run_id"],
        ["id"],
        ondelete="SET NULL",
    )
    op.create_index("ix_artifacts_run_id", "artifacts", ["run_id"])


def downgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)

    op.drop_constraint("fk_artifacts_run_id_task_runs", "artifacts", type_="foreignkey")
    _drop_index_if_exists("ix_artifacts_run_id", "artifacts")
    op.drop_column("artifacts", "size")
    op.drop_column("artifacts", "mime_type")
    op.drop_column("artifacts", "run_id")

    op.drop_constraint("fk_task_runs_agent_id_agents", "task_runs", type_="foreignkey")
    _drop_index_if_exists("ix_task_runs_agent_id", "task_runs")
    op.drop_column("task_runs", "error_summary")
    op.drop_column("task_runs", "exit_summary")
    op.drop_column("task_runs", "input_payload")
    op.drop_column("task_runs", "agent_id")

    op.add_column("tasks", sa.Column("assignee_agent", sa.String(length=255), nullable=True))
    op.drop_constraint("fk_tasks_assigned_agent_id_agents", "tasks", type_="foreignkey")
    op.drop_constraint("fk_tasks_project_id_projects", "tasks", type_="foreignkey")
    _drop_index_if_exists("ix_tasks_assigned_agent_id", "tasks")
    _drop_index_if_exists("ix_tasks_project_id", "tasks")
    op.drop_column("tasks", "assigned_agent_id")
    op.drop_column("tasks", "execution_summary")
    op.drop_column("tasks", "acceptance_criteria")
    op.drop_column("tasks", "project_id")

    op.drop_constraint("fk_goals_project_id_projects", "goals", type_="foreignkey")
    _drop_index_if_exists("ix_goals_project_id", "goals")
    op.drop_column("goals", "project_id")

    if "agents" in inspector.get_table_names():
        op.drop_table("agents")
    if "projects" in inspector.get_table_names():
        op.drop_table("projects")

    goal_status_v01 = postgresql.ENUM(
        "new",
        "planning",
        "active",
        "paused",
        "done",
        "failed",
        "canceled",
        name="goal_status_v01",
    )
    task_status_v01 = postgresql.ENUM(
        "draft",
        "ready",
        "running",
        "blocked",
        "review",
        "done",
        "failed",
        "canceled",
        name="task_status_v01",
    )
    task_run_status_v01 = postgresql.ENUM(
        "running",
        "blocked",
        "review",
        "done",
        "failed",
        "canceled",
        name="task_run_status_v01",
    )
    step_run_status_v01 = postgresql.ENUM(
        "running",
        "success",
        "partial",
        "failed",
        "blocked",
        "review",
        name="step_run_status_v01",
    )
    artifact_type_v01 = postgresql.ENUM(
        "text",
        "file",
        "link",
        "json",
        "report",
        "patch",
        "other",
        name="artifact_type_v01",
    )

    goal_status_v01.create(bind, checkfirst=True)
    task_status_v01.create(bind, checkfirst=True)
    task_run_status_v01.create(bind, checkfirst=True)
    step_run_status_v01.create(bind, checkfirst=True)
    artifact_type_v01.create(bind, checkfirst=True)

    op.execute(
        """
        ALTER TABLE goals
        ALTER COLUMN status TYPE goal_status_v01
        USING (
          CASE status::text
            WHEN 'cancelled' THEN 'canceled'
            ELSE status::text
          END
        )::goal_status_v01
        """
    )
    op.execute("DROP TYPE goal_status")
    op.execute("ALTER TYPE goal_status_v01 RENAME TO goal_status")

    op.execute(
        """
        ALTER TABLE tasks
        ALTER COLUMN status TYPE task_status_v01
        USING (
          CASE status::text
            WHEN 'new' THEN 'draft'
            WHEN 'planned' THEN 'draft'
            WHEN 'cancelled' THEN 'canceled'
            ELSE status::text
          END
        )::task_status_v01
        """
    )
    op.execute("DROP TYPE task_status")
    op.execute("ALTER TYPE task_status_v01 RENAME TO task_status")

    op.execute(
        """
        ALTER TABLE task_runs
        ALTER COLUMN status TYPE task_run_status_v01
        USING (
          CASE status::text
            WHEN 'pending' THEN 'running'
            WHEN 'succeeded' THEN 'done'
            WHEN 'cancelled' THEN 'canceled'
            ELSE status::text
          END
        )::task_run_status_v01
        """
    )
    op.execute("DROP TYPE task_run_status")
    op.execute("ALTER TYPE task_run_status_v01 RENAME TO task_run_status")

    op.execute(
        """
        ALTER TABLE step_runs
        ALTER COLUMN status TYPE step_run_status_v01
        USING (
          CASE status::text
            WHEN 'succeeded' THEN 'success'
            WHEN 'cancelled' THEN 'failed'
            ELSE status::text
          END
        )::step_run_status_v01
        """
    )
    op.execute("DROP TYPE step_run_status")
    op.execute("ALTER TYPE step_run_status_v01 RENAME TO step_run_status")

    op.execute(
        """
        ALTER TABLE artifacts
        ALTER COLUMN artifact_type TYPE artifact_type_v01
        USING (
          CASE artifact_type::text
            WHEN 'report_markdown' THEN 'report'
            WHEN 'structured_json' THEN 'json'
            WHEN 'log_bundle' THEN 'file'
            WHEN 'patch_diff' THEN 'patch'
            WHEN 'generated_file' THEN 'file'
            ELSE artifact_type::text
          END
        )::artifact_type_v01
        """
    )
    op.execute("DROP TYPE artifact_type")
    op.execute("ALTER TYPE artifact_type_v01 RENAME TO artifact_type")

    for enum_name in ("agent_status", "agent_type"):
        op.execute(f"DROP TYPE IF EXISTS {enum_name}")
