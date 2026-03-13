# Post-MVP Implementation Brief

## Task Runtime Hardening + Mnemos MCP Integration

## 1. Background

The MVP is already functional.

Current architecture assumptions:

- The task system exists and is usable at MVP level.
- Mnemos is already connected to the agent via MCP.
- Mnemos must remain an external memory service.
- Mnemos is not the execution engine and must not become the task state store.

Mnemos is designed as a memory gateway:

- PostgreSQL is the source of truth.
- Qdrant is used for semantic retrieval.
- FastAPI and MCP are exposed for integration.
- Agent-generated memory is expected to go through candidate/review
  governance before becoming accepted memory.
  :contentReference[oaicite:1]{index=1}

This phase is about turning the MVP into an operational alpha:

- predictable task execution,
- explicit lifecycle and auditability,
- disciplined usage of Mnemos through MCP,
- human intervention at key points,
- visibility into both runtime and memory behavior.

---

## 2. Goals

### Primary goals

- Harden task execution and lifecycle management.
- Separate operational state from semantic memory.
- Formalize agent interaction with Mnemos through MCP.
- Add human-in-the-loop controls.
- Improve UI and observability for real usage.

### Non-goals

Do not do the following in this phase:

- expand into complex multi-agent orchestration,
- redesign Mnemos into a runtime store,
- write full operational logs into Mnemos,
- add localhost-oriented auth hardening,
- build autonomous self-improvement loops,
- write memory after every agent step.

---

## 3. Architectural rules

### 3.1 Runtime state vs memory

The task runtime must own:

- task status,
- subtask status,
- run state,
- retries,
- step execution details,
- orchestration,
- approvals,
- pause/resume state.

Mnemos must own only semantic memory:

- durable facts,
- accepted summaries,
- reflections,
- lessons learned,
- reusable decisions,
- linked evidence,
- candidate memory awaiting review.

This matches Mnemos’s current model: structured memory in PostgreSQL,
semantic retrieval via Qdrant, REST/MCP access, candidate proposals,
shortlist/review workflows, provenance fields, and superseding replaced
memory. :contentReference[oaicite:2]{index=2}

### 3.2 Integration boundary

The task system must never call Mnemos MCP tools directly from scattered
business logic or UI handlers.

All Mnemos interactions must go through a dedicated internal adapter/service layer.

### 3.3 Governance rule

Agent-generated memory must not be inserted directly as accepted memory.

It must be proposed as candidate memory first and then reviewed through the
governance flow supported by Mnemos.
:contentReference[oaicite:3]{index=3}

---

## 4. Scope of work

### Phase A. Harden the task runtime

#### A.1 Task lifecycle / state machine

Implement an explicit lifecycle for tasks and subtasks.

Required statuses:

- `draft`
- `ready`
- `running`
- `blocked`
- `review`
- `done`
- `failed`
- `canceled`

Requirements:

- Define all valid transitions.
- Reject invalid transitions at API/service level.
- Track transition actor: `system`, `agent`, or `human`.
- Track transition reason and timestamp.

Acceptance criteria:

- Invalid transitions are rejected.
- Every task and subtask has a valid status at all times.
- Transition history is queryable.

---

#### A.2 Execution run model

Introduce explicit execution entities:

- `task_run`
- `step_run`

Each `task_run` must support:

- task reference,
- run number,
- current status,
- started_at,
- finished_at,
- final outcome,
- replan count.

Each `step_run` must support:

- parent run reference,
- step order,
- step type,
- input summary,
- tool(s) invoked,
- status (`success`, `partial`, `failed`),
- output summary,
- artifacts created,
- started_at,
- finished_at,
- retry_count,
- structured error data.

Acceptance criteria:

- A task can have multiple runs.
- Every run has an ordered list of steps.
- Failed runs and retried runs are clearly distinguishable.

---

#### A.3 Tool result contract

Standardize tool adapter output.

Required internal result shape:

- `status`
- `summary`
- `artifacts`
- `logs`
- `error_code`
- `error_message`
- `requires_human`
- `suggested_next_action`

Requirements:

- Apply this shape to all tool wrappers where feasible.
- Add timeout handling.
- Add retry policy.
- Mark dangerous or idempotency-sensitive actions.

Acceptance criteria:

- Step execution records always store normalized result data.
- Partial success is representable.
- Human escalation can be triggered explicitly.

---

#### A.4 Audit trail

Implement a complete execution audit trail.

Track at minimum:

- task created,
- task updated,
- plan generated,
- plan approved,
- plan rejected,
- run started,
- step started,
- step finished,
- retry triggered,
- replan triggered,
- human override,
- task paused,
- task resumed,
- task completed,
- task failed,
- memory retrieved,
- memory proposed.

Acceptance criteria:

- Every important system action is traceable.
- A human can reconstruct what happened in a run without reading raw logs.

---

#### A.5 Human-in-the-loop controls

Add first-class operational controls.

Required controls:

- approve plan,
- reject plan,
- pause execution,
- resume execution,
- retry failed step,
- replan task,
- stop task,
- edit generated subtasks.

Acceptance criteria:

- A human can intervene without breaking task integrity.
- Agent execution respects pause/review states.

---

### Phase B. Formalize Mnemos usage through MCP

#### B.1 Memory interaction policy

Create a written and enforced policy describing when Mnemos may be read and
when it may be written.

### Allowed read checkpoints

The agent may query Mnemos:

- before initial planning,
- before replanning,
- before resuming a blocked task,
- before executing a subtask that lacks enough context,
- on explicit human request.

### Allowed write checkpoints

The agent may propose memory:

- after task completion,
- after meaningful failure with reusable lessons,
- after human correction that changes future behavior,
- after creation of a durable artifact worth remembering,
- after approved planning only if the plan contains reusable knowledge.

### Forbidden write points

The agent must not write to Mnemos:

- after every tool call,
- after transient intermediate reasoning,
- after noisy retries,
- when the content is trivial,
- when the content is near-duplicate,
- when evidence/provenance is missing.

Acceptance criteria:

- Reads and writes happen only at defined checkpoints.
- Policy is encoded in service logic, not only in docs.

---

#### B.2 Mnemos adapter layer

Create or refine a dedicated adapter for Mnemos MCP integration.

Requirements:

- Wrap Mnemos MCP access behind internal service methods.
- Normalize responses into internal models.
- Keep raw MCP transport details out of orchestration code and UI code.

Suggested internal methods:

- `get_relevant_context(task, subtask, scope)`
- `get_related_memory(task_id, artifact_refs)`
- `propose_completion_summary(task_id, run_id, payload)`
- `propose_failure_summary(task_id, run_id, payload)`
- `propose_decision_record(task_id, run_id, payload)`

Implementation note:
Use Mnemos’s existing MCP / API capabilities for querying memory and
proposing candidate memory, rather than inventing a second memory interface.
Mnemos already exposes query, candidate proposal, and review-oriented flows.
:contentReference[oaicite:4]{index=4}

Acceptance criteria:

- All Mnemos access goes through a single adapter/service boundary.
- The runtime can swap or mock Mnemos integration in tests.

---

#### B.3 Retrieval contract

Implement a compact, explainable retrieval format.

Retrieval input should include:

- task title,
- task summary,
- project/repo/domain scope,
- optional artifact references,
- optional subtask context.

Retrieval output should be normalized into:

- `facts`
- `reflections`
- `related_tasks`
- `linked_artifacts`
- `source_ids`

Rules:

- Enforce `top_k` limits.
- Prefer project-local or domain-local memory over broad/global memory.
- Drop low-relevance results.
- Return compact summaries, not raw memory dumps.

Acceptance criteria:

- Retrieval never floods the runtime with unnecessary context.
- Retrieved memory can be shown in UI as a bounded list.

---

#### B.4 Memory proposal contract

Whenever the system proposes memory to Mnemos, attach provenance.

Required metadata:

- `task_id`
- `run_id`
- `step_id` when applicable
- `agent_id`
- `project_scope`
- `artifact_refs`
- `proposal_reason`
- `evidence_ref`

This aligns with Mnemos’s provenance-oriented review model, which includes
evidence fields and source linkage in candidate workflows.
:contentReference[oaicite:5]{index=5}

Acceptance criteria:

- Every candidate memory proposal is traceable back to runtime context.
- Low-trust, evidence-free proposals are rejected before submission.

---

#### B.5 Candidate governance integration

Respect Mnemos governance instead of bypassing it.

Requirements:

- All agent-generated memory goes into candidate flow first.
- Show candidate status in the task system UI.
- Track whether a proposal is pending review, shortlisted, accepted,
  rejected, or superseded.

Mnemos already supports candidate proposals, shortlist/review workflows,
review sessions, and upsert behavior that can mark replaced memory as
superseded. :contentReference[oaicite:6]{index=6}

Acceptance criteria:

- Agent output never lands as accepted memory without review path.
- Candidate lifecycle is visible in the UI.

---

### Phase C. UI for operational use

#### C.1 Task details page

Add or improve the following sections:

- current task status,
- current run,
- latest step,
- blockers,
- execution timeline,
- artifacts,
- memory used,
- memory proposed,
- available human actions.

Acceptance criteria:

- A human can understand current task state in under 10 seconds.
- The page clearly distinguishes runtime state from memory state.

---

#### C.2 Memory visibility

Add dedicated UI blocks:

- `Memory used`
- `Memory proposed`
- `Candidate review status`

Each memory item shown in UI should include:

- short statement,
- type,
- confidence if available,
- provenance/source,
- link to originating task or artifact where possible.

Acceptance criteria:

- It is obvious what context influenced the agent.
- It is obvious what new knowledge the agent attempted to save.

---

#### C.3 Operational filters

Add task list filters:

- running too long,
- blocked,
- failed,
- waiting for human,
- retrying,
- has pending memory proposals.

Acceptance criteria:

- Operators can quickly find stuck or review-worthy items.

---

#### C.4 Plan/change visibility

Show:

- original plan vs current plan,
- generated subtasks vs human-edited subtasks,
- proposed candidate memory vs accepted/rejected outcome when available.

Acceptance criteria:

- Replanning and human correction are visible, not hidden inside logs.

---

### Phase D. Observability and quality metrics

#### D.1 Runtime metrics

Track:

- task completion rate,
- task failure rate,
- median completion time,
- retries per run,
- blocked task count,
- human interventions per task,
- replan rate.

#### D.2 Memory metrics

Track:

- retrieval calls per task,
- average retrieved item count,
- candidate proposal count,
- accepted candidate count,
- rejected candidate count,
- superseded memory count,
- proposal acceptance rate,
- tasks using memory vs tasks not using memory.

#### D.3 Quality review fields

Add human-review fields on completed tasks:

- goal achieved: `yes/no/partial`
- plan quality: `good/acceptable/poor`
- memory usefulness: `useful/noisy/not needed`
- manual rescue needed: `yes/no`
- unnecessary subtask count

#### D.4 Traceability

For every completed run, preserve:

- retrieved memory IDs,
- proposed memory IDs,
- artifact IDs,
- final outcome.

Acceptance criteria:

- The team can measure whether memory actually helps execution.
- The team can identify noise, over-retrieval, and weak proposal quality.

---

### Phase E. Anti-noise and guardrails

#### E.1 Anti-noise checks for memory proposals

Before proposing memory, run checks for:

- exact duplicates,
- near duplicates,
- low-information statements,
- trivial operational events,
- missing evidence/provenance.

Acceptance criteria:

- Mnemos does not become a dumping ground for runtime noise.

---

#### E.2 Execution guardrails

Implement:

- max step count per run,
- max retries per step,
- max replans per task,
- timeout policies,
- repeated-failure escalation.

Acceptance criteria:

- The system cannot loop forever on the same bad pattern.

---

#### E.3 Artifact linking discipline

All durable outputs should be referenceable.

Requirements:

- artifacts have stable IDs,
- tasks link to artifacts,
- memory proposals can link to artifacts,
- UI can navigate across task ↔ artifact ↔ memory.

Acceptance criteria:

- Durable outputs are discoverable and traceable across the system.

---

## 5. Recommended implementation order

### Sprint 1

- task lifecycle / state machine
- execution run model
- tool result contract
- audit trail

### Sprint 2

- human-in-the-loop controls
- Mnemos interaction policy
- Mnemos adapter layer
- retrieval contract

### Sprint 3

- memory proposal contract
- candidate governance integration
- memory visibility in UI
- operational filters

### Sprint 4

- runtime metrics
- memory metrics
- anti-noise protections
- traceability polish

---

## 6. Definition of done

This phase is complete when:

- tasks execute through an explicit lifecycle,
- each task run and step run is traceable,
- humans can intervene safely,
- Mnemos remains an external MCP memory service,
- runtime state is clearly separated from semantic memory,
- memory reads happen only at defined checkpoints,
- memory writes go through candidate governance,
- the UI shows both retrieved memory and proposed memory,
- metrics exist for execution quality and memory usefulness.

---

## 7. Notes for Codex

Implementation expectations:

- keep service boundaries small and testable,
- isolate Mnemos integration behind a dedicated adapter,
- do not embed MCP access directly in UI handlers,
- preserve backward compatibility with the MVP where reasonable,
- keep migrations explicit,
- add smoke/integration tests for task lifecycle transitions, step execution
  recording, retrieval checkpoint execution, candidate proposal creation, and
  candidate review visibility in UI.

Expected outputs:

- architecture updates,
- phased implementation PRs,
- migrations if needed,
- tests,
- operator-facing documentation.
