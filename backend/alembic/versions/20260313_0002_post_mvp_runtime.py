"""post-mvp runtime foundation"""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql


revision = "20260313_0002"
down_revision = "20260312_0001"
branch_labels = None
depends_on = None


task_status_v2 = postgresql.ENUM(
    "draft",
    "ready",
    "running",
    "blocked",
    "review",
    "done",
    "failed",
    "canceled",
    name="task_status_v2",
)
task_run_status = postgresql.ENUM(
    "running",
    "blocked",
    "review",
    "done",
    "failed",
    "canceled",
    name="task_run_status",
    create_type=False,
)
step_run_status = postgresql.ENUM(
    "running",
    "success",
    "partial",
    "failed",
    "blocked",
    "review",
    name="step_run_status",
    create_type=False,
)
actor_type = postgresql.ENUM(
    "system",
    "agent",
    "human",
    name="actor_type",
    create_type=False,
)
memory_direction = postgresql.ENUM(
    "retrieved",
    "proposed",
    name="memory_direction",
    create_type=False,
)
memory_candidate_status = postgresql.ENUM(
    "pending_review",
    "shortlisted",
    "accepted",
    "rejected",
    "superseded",
    name="memory_candidate_status",
    create_type=False,
)
goal_achieved = postgresql.ENUM(
    "yes",
    "no",
    "partial",
    name="goal_achieved",
    create_type=False,
)
plan_quality = postgresql.ENUM(
    "good",
    "acceptable",
    "poor",
    name="plan_quality",
    create_type=False,
)
memory_usefulness = postgresql.ENUM(
    "useful",
    "noisy",
    "not_needed",
    name="memory_usefulness",
    create_type=False,
)


def upgrade() -> None:
    bind = op.get_bind()

    task_status_v2.create(bind, checkfirst=True)
    task_run_status.create(bind, checkfirst=True)
    step_run_status.create(bind, checkfirst=True)
    actor_type.create(bind, checkfirst=True)
    memory_direction.create(bind, checkfirst=True)
    memory_candidate_status.create(bind, checkfirst=True)
    goal_achieved.create(bind, checkfirst=True)
    plan_quality.create(bind, checkfirst=True)
    memory_usefulness.create(bind, checkfirst=True)

    op.execute(
        """
        ALTER TABLE tasks
        ALTER COLUMN status TYPE task_status_v2
        USING (
          CASE status::text
            WHEN 'planned' THEN 'draft'
            WHEN 'todo' THEN 'ready'
            WHEN 'in_progress' THEN 'running'
            WHEN 'blocked' THEN 'blocked'
            WHEN 'done' THEN 'done'
            WHEN 'failed' THEN 'failed'
            WHEN 'canceled' THEN 'canceled'
          END
        )::task_status_v2
        """
    )
    op.execute("DROP TYPE task_status")
    op.execute("ALTER TYPE task_status_v2 RENAME TO task_status")
    op.add_column("tasks", sa.Column("original_plan", postgresql.JSONB(astext_type=sa.Text()), nullable=True))
    op.add_column("tasks", sa.Column("current_plan", postgresql.JSONB(astext_type=sa.Text()), nullable=True))

    op.create_table(
        "task_runs",
        sa.Column("task_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("run_number", sa.Integer(), nullable=False),
        sa.Column("status", task_run_status, nullable=False),
        sa.Column("final_outcome", sa.String(length=255), nullable=True),
        sa.Column("replan_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("started_by", sa.String(length=255), nullable=True),
        sa.Column("finished_by", sa.String(length=255), nullable=True),
        sa.Column("finish_reason", sa.Text(), nullable=True),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("finished_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column(
            "trace_summary",
            postgresql.JSONB(astext_type=sa.Text()),
            nullable=False,
            server_default=sa.text("'{}'::jsonb"),
        ),
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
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
        sa.ForeignKeyConstraint(["task_id"], ["tasks.id"], ondelete="CASCADE"),
    )
    op.create_index("ix_task_runs_task_id", "task_runs", ["task_id"])
    op.create_index("ix_task_runs_status", "task_runs", ["status"])

    op.create_table(
        "step_runs",
        sa.Column("task_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("task_run_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("step_order", sa.Integer(), nullable=False),
        sa.Column("step_type", sa.String(length=255), nullable=False),
        sa.Column("input_summary", sa.Text(), nullable=True),
        sa.Column(
            "tool_names",
            postgresql.JSONB(astext_type=sa.Text()),
            nullable=False,
            server_default=sa.text("'[]'::jsonb"),
        ),
        sa.Column("status", step_run_status, nullable=False),
        sa.Column("output_summary", sa.Text(), nullable=True),
        sa.Column(
            "artifact_ids",
            postgresql.JSONB(astext_type=sa.Text()),
            nullable=False,
            server_default=sa.text("'[]'::jsonb"),
        ),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("finished_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("retry_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("error_code", sa.String(length=255), nullable=True),
        sa.Column("error_message", sa.Text(), nullable=True),
        sa.Column("requires_human", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("suggested_next_action", sa.Text(), nullable=True),
        sa.Column(
            "result_payload",
            postgresql.JSONB(astext_type=sa.Text()),
            nullable=False,
            server_default=sa.text("'{}'::jsonb"),
        ),
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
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
        sa.ForeignKeyConstraint(["task_id"], ["tasks.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["task_run_id"], ["task_runs.id"], ondelete="CASCADE"),
    )
    op.create_index("ix_step_runs_task_id", "step_runs", ["task_id"])
    op.create_index("ix_step_runs_task_run_id", "step_runs", ["task_run_id"])
    op.create_index("ix_step_runs_status", "step_runs", ["status"])

    op.create_table(
        "audit_events",
        sa.Column("task_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("task_run_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("step_run_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("event_type", sa.String(length=255), nullable=False),
        sa.Column("actor_type", actor_type, nullable=False),
        sa.Column("actor_id", sa.String(length=255), nullable=True),
        sa.Column("reason", sa.Text(), nullable=True),
        sa.Column("summary", sa.Text(), nullable=True),
        sa.Column(
            "payload_json",
            postgresql.JSONB(astext_type=sa.Text()),
            nullable=False,
            server_default=sa.text("'{}'::jsonb"),
        ),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.ForeignKeyConstraint(["task_id"], ["tasks.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["task_run_id"], ["task_runs.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["step_run_id"], ["step_runs.id"], ondelete="CASCADE"),
    )
    op.create_index("ix_audit_events_task_id", "audit_events", ["task_id"])
    op.create_index("ix_audit_events_task_run_id", "audit_events", ["task_run_id"])
    op.create_index("ix_audit_events_step_run_id", "audit_events", ["step_run_id"])
    op.create_index("ix_audit_events_event_type", "audit_events", ["event_type"])

    op.create_table(
        "memory_records",
        sa.Column("task_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("task_run_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("step_run_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("direction", memory_direction, nullable=False),
        sa.Column("external_id", sa.String(length=255), nullable=True),
        sa.Column("item_type", sa.String(length=100), nullable=False),
        sa.Column("statement", sa.Text(), nullable=False),
        sa.Column("confidence", sa.String(length=50), nullable=True),
        sa.Column("provenance", sa.Text(), nullable=True),
        sa.Column(
            "source_ids",
            postgresql.JSONB(astext_type=sa.Text()),
            nullable=False,
            server_default=sa.text("'[]'::jsonb"),
        ),
        sa.Column(
            "artifact_refs",
            postgresql.JSONB(astext_type=sa.Text()),
            nullable=False,
            server_default=sa.text("'[]'::jsonb"),
        ),
        sa.Column("candidate_status", memory_candidate_status, nullable=True),
        sa.Column("evidence_ref", sa.Text(), nullable=True),
        sa.Column(
            "payload_json",
            postgresql.JSONB(astext_type=sa.Text()),
            nullable=False,
            server_default=sa.text("'{}'::jsonb"),
        ),
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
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
        sa.ForeignKeyConstraint(["task_id"], ["tasks.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["task_run_id"], ["task_runs.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["step_run_id"], ["step_runs.id"], ondelete="CASCADE"),
    )
    op.create_index("ix_memory_records_task_id", "memory_records", ["task_id"])
    op.create_index("ix_memory_records_task_run_id", "memory_records", ["task_run_id"])
    op.create_index("ix_memory_records_step_run_id", "memory_records", ["step_run_id"])
    op.create_index("ix_memory_records_direction", "memory_records", ["direction"])
    op.create_index("ix_memory_records_external_id", "memory_records", ["external_id"])
    op.add_column("tasks", sa.Column("goal_achieved", goal_achieved, nullable=True))
    op.add_column("tasks", sa.Column("plan_quality", plan_quality, nullable=True))
    op.add_column("tasks", sa.Column("memory_usefulness", memory_usefulness, nullable=True))
    op.add_column("tasks", sa.Column("manual_rescue_needed", sa.Boolean(), nullable=True))
    op.add_column("tasks", sa.Column("unnecessary_subtask_count", sa.Integer(), nullable=True))


def downgrade() -> None:
    op.drop_column("tasks", "unnecessary_subtask_count")
    op.drop_column("tasks", "manual_rescue_needed")
    op.drop_column("tasks", "memory_usefulness")
    op.drop_column("tasks", "plan_quality")
    op.drop_column("tasks", "goal_achieved")
    op.drop_index("ix_memory_records_external_id", table_name="memory_records")
    op.drop_index("ix_memory_records_direction", table_name="memory_records")
    op.drop_index("ix_memory_records_step_run_id", table_name="memory_records")
    op.drop_index("ix_memory_records_task_run_id", table_name="memory_records")
    op.drop_index("ix_memory_records_task_id", table_name="memory_records")
    op.drop_table("memory_records")

    op.drop_index("ix_audit_events_event_type", table_name="audit_events")
    op.drop_index("ix_audit_events_step_run_id", table_name="audit_events")
    op.drop_index("ix_audit_events_task_run_id", table_name="audit_events")
    op.drop_index("ix_audit_events_task_id", table_name="audit_events")
    op.drop_table("audit_events")

    op.drop_index("ix_step_runs_status", table_name="step_runs")
    op.drop_index("ix_step_runs_task_run_id", table_name="step_runs")
    op.drop_index("ix_step_runs_task_id", table_name="step_runs")
    op.drop_table("step_runs")

    op.drop_index("ix_task_runs_status", table_name="task_runs")
    op.drop_index("ix_task_runs_task_id", table_name="task_runs")
    op.drop_table("task_runs")
    op.drop_column("tasks", "current_plan")
    op.drop_column("tasks", "original_plan")

    old_task_status = postgresql.ENUM(
        "planned",
        "todo",
        "in_progress",
        "blocked",
        "done",
        "failed",
        "canceled",
        name="task_status_old",
    )
    old_task_status.create(op.get_bind(), checkfirst=True)
    op.execute(
        """
        ALTER TABLE tasks
        ALTER COLUMN status TYPE task_status_old
        USING (
          CASE status::text
            WHEN 'draft' THEN 'planned'
            WHEN 'ready' THEN 'todo'
            WHEN 'running' THEN 'in_progress'
            WHEN 'blocked' THEN 'blocked'
            WHEN 'review' THEN 'blocked'
            WHEN 'done' THEN 'done'
            WHEN 'failed' THEN 'failed'
            WHEN 'canceled' THEN 'canceled'
          END
        )::task_status_old
        """
    )
    op.execute("DROP TYPE task_status")
    op.execute("ALTER TYPE task_status_old RENAME TO task_status")

    op.execute("DROP TYPE memory_candidate_status")
    op.execute("DROP TYPE memory_direction")
    op.execute("DROP TYPE actor_type")
    op.execute("DROP TYPE memory_usefulness")
    op.execute("DROP TYPE plan_quality")
    op.execute("DROP TYPE goal_achieved")
    op.execute("DROP TYPE step_run_status")
    op.execute("DROP TYPE task_run_status")
