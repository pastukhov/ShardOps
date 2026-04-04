# Local Development

## Prerequisites

- Docker + Docker Compose
- Python 3.12+
- `uv`
- Node.js 18+

## Quick Start

1. Start infra:

```bash
docker compose up -d postgres redis
```

2. Apply backend migrations:

```bash
cd backend
uv run alembic upgrade head
```

3. Run backend:

```bash
cd backend
uv run uvicorn app.main:app --reload
```

4. Run frontend:

```bash
cd frontend
npm install
npm run dev
```

5. Open:

- frontend: `http://localhost:5173`
- backend API: `http://localhost:8010/api` in compose setups, or local uvicorn port if running directly

## Repository-Backed Development

v0.3 adds repository/workspace/delivery flows. For local testing, use a local
Git fixture instead of a remote service dependency.

Suggested setup:

1. Create or point to a local Git repository fixture.
2. Register it through `POST /api/repositories`.
3. Dispatch and execute a task that includes `repository_id` in the task or run
   payload.
4. Inspect the resulting workspace, changed-files, diff, and delivery records
   through the API or UI.

## Useful Commands

```bash
docker compose up --build
docker compose logs -f backend
docker compose logs -f frontend
```

## Tests

Backend:

```bash
cd backend
uv run python -m pytest -q
```

Frontend:

```bash
cd frontend
npm run build
npm run test
```

v0.3 repository-backed verification:

```bash
cd backend
uv run python -m pytest tests/test_v03_repo_execution.py tests/test_v03_delivery_api.py tests/test_v03_foundations_api.py -q
cd frontend
npm run build
npm run test -- --run
```

## Inspecting Results

- repository records: `GET /api/repositories`
- workspaces: `GET /api/workspaces?run_id=<run-id>`
- deliveries: `GET /api/deliveries?run_id=<run-id>`
- artifacts: `GET /api/artifacts?run_id=<run-id>`
- execution profiles: `GET /api/execution-profiles`

## Notes

- The backend keeps workspace and repository cache data under `data/`.
- `data/workspaces/` and `data/repository-cache/` are runtime directories.
- If you want to start from a clean local state, remove the generated runtime
  directories before restarting compose.
- Keep secrets out of `auth.json`; use environment variables for local tokens.
