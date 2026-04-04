# Workspaces

## What A Workspace Is

A workspace is the persisted filesystem context for a single run.

It records:

- run id
- repository id
- filesystem path
- base revision
- workspace branch name
- lifecycle status
- retention policy
- cleanup state
- timestamps and metadata summary

## Lifecycle

Typical states:

- `pending`
- `ready`
- `active`
- `completed`
- `cleanup_pending`
- `cleaned`

The actual backend can also surface cleanup sub-states such as requested,
in-progress, completed, or failed.

### Recommended flow

1. workspace record is created for the run
2. clone or checkout happens in the workspace path
3. base revision is selected and recorded
4. branch is created for the run
5. execution modifies files
6. workspace is marked completed
7. cleanup is requested or deferred by retention policy
8. cleanup metadata is persisted before deletion

## Retention Policy

Retention controls what happens after a run finishes.

- `delete_on_completion` for ephemeral workspaces
- `retain_until_cleanup` when cleanup is deferred
- `retain` when operators want to preserve the workspace

The operator UI should show this clearly so workspace state does not look
destructive or hidden.

## Cleanup

Cleanup must be conservative:

- persist metadata before removing files
- record a cleanup audit event
- do not delete without an explicit cleanup request or policy decision
- keep enough information to inspect what happened later

If a workspace is still valuable for debugging or delivery review, retention
can override immediate deletion.

## Retry Behavior

Retrying a task can use a fresh workspace or an explicit reuse mode.

The default operational posture should favor a fresh workspace because it gives
the most reproducible result and avoids stale filesystem state.

## UI Expectations

The run details page should surface:

- workspace id
- repository link
- base revision
- branch name
- execution profile
- retention policy
- cleanup state

That keeps workspace state observable from the operator console instead of
forcing backend inspection.
