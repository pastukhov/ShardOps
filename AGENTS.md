# AGENTS.md - ShardOps Development Guide

This document provides guidance for agents working in this repository.

## Project Structure

```
ShardOps/
├── backend/           # FastAPI Python backend
│   ├── app/           # Application code (API, services, models, schemas)
│   ├── tests/         # pytest test suite
│   └── alembic/       # Database migrations
├── frontend/         # React + TypeScript frontend
│   ├── src/           # React components, pages, utilities
│   └── tests/         # Test utilities and setup
└── mcp-task-server/  # MCP server component
```

## Build, Lint, and Test Commands

### Backend (Python)

**Run the backend:**
```bash
cd backend
uv run uvicorn app.main:app --reload
```

**Run all tests:**
```bash
cd backend
uv run pytest
```

**Run a single test:**
```bash
cd backend
uv run pytest tests/test_phase2_api.py::test_goal_can_be_resumed_from_planning
```

**Run tests matching a pattern:**
```bash
cd backend
uv run pytest -k "memory"
```

**Test requirements:** Tests require PostgreSQL running on `localhost:55432` with user `postgres`/`postgres`. The test suite automatically creates/drops a temporary database for each session.

### Frontend (TypeScript/React)

**Run development server:**
```bash
cd frontend
npm run dev
```

**Build for production:**
```bash
cd frontend
npm run build
```

**Run unit tests (Vitest):**
```bash
cd frontend
npm run test
```

**Run smoke tests (Playwright):**
```bash
cd frontend
npm run test:smoke
```

## Code Style Guidelines

### Python (Backend)

**Imports:**
- Use absolute imports (e.g., `from app.api.deps import get_db_session`)
- Group imports: stdlib, third-party, local
- Sort within groups alphabetically

**Formatting:**
- Follow PEP 8 (enforced by pytest's default behavior)
- 88-character line length (Black default)
- Use type hints for all function signatures

**Naming:**
- `snake_case` for functions, variables, module names
- `PascalCase` for classes
- `SCREAMING_SNAKE_CASE` for constants

**Error Handling:**
- Use custom exception classes inheriting from `AppError` in `app/core/exceptions.py`
- `NotFoundError` (404), `ConflictError` (409), `ValidationError` (422)
- Return appropriate HTTP status codes

**Pydantic Models:**
- Use Pydantic v2 for request/response schemas
- Use `BaseModel` with type annotations
- Prefer `Field()` for validation and defaults

**SQLAlchemy Models:**
- Use declarative style with `Mapped[]` and `mapped_column()`
- Follow mixin pattern: `UUIDPrimaryKeyMixin`, `TimestampMixin`, `MetadataMixin`
- Define relationships with proper back_populates

**FastAPI Routes:**
- Use dependency injection for DB sessions
- Return Pydantic models as response_model
- Use appropriate HTTP verbs (GET, POST, PATCH, DELETE)
- Define tags for API documentation

### TypeScript/React (Frontend)

**TypeScript:**
- Strict mode enabled (`strict: true` in tsconfig)
- Enable `noUnusedLocals` and `noUnusedParameters`
- Use explicit types, avoid `any`

**Naming:**
- PascalCase for components and TypeScript types
- camelCase for variables, functions, hooks
- SCREAMING_SNAKE_CASE for constants
- Prefix components with feature context (e.g., `TaskDetailsPage`)

**Components:**
- Use functional components with hooks
- Prefer explicit return types for complex components
- Use `.tsx` extension for components with JSX

**Imports:**
- Use absolute imports from `src/` (configured via `baseUrl`)
- Group: external (React, TanStack Query), internal (components, pages), utilities

**Testing:**
- Vitest for unit tests with React Testing Library
- Place tests alongside component in `__tests__/` directory
- Use `render.tsx` test utilities for component testing

**State Management:**
- Use TanStack Query for server state
- Use React hooks for local UI state

## Common Patterns

### Backend Service Pattern

```python
class TaskService:
    def __init__(self, db: Session) -> None:
        self.db = db

    def get_task(self, task_id: uuid.UUID) -> TaskResponse:
        task = self.db.get(Task, task_id)
        if not task:
            raise NotFoundError(f"Task {task_id} not found")
        return TaskResponse.model_validate(task)
```

### Frontend API Call Pattern

```typescript
import { client } from '../lib/api/client';

export async function getTask(taskId: string) {
  const response = await client.get<Task>(`/tasks/${taskId}`);
  return response.data;
}
```

### Adding a New API Route

1. Create schema in `app/schemas/`
2. Add model in `app/models/`
3. Add service method in `app/services/`
4. Add route in `app/api/routes/`
5. Register router in `app/api/router.py`

### Database Migrations

```bash
cd backend
uv run alembic revision --autogenerate -m "description"
uv run alembic upgrade head
```

## Testing Conventions

### Backend Tests
- Test files in `tests/` prefixed with `test_`
- Use `client` fixture for API testing
- Use `monkeypatch` for mocking
- Create temporary database per session

### Frontend Tests
- Test files in `src/**/__tests__/*.test.{ts,tsx}`
- Use Vitest + React Testing Library
- Test user interactions, not implementation details

## Tool calling rules

When using the bash tool, ALWAYS provide both fields:

- `command`: a single shell command string
- `description`: a short sentence describing why the command is needed

Never call bash with missing fields.
Never emit pseudo tool calls in plain text.
If unsure, use a simpler command.
