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

## Tests

Backend:

```bash
cd backend
uv run pytest -q
```

Frontend:

```bash
cd frontend
npm run build
npm run test
```

Smoke:

```bash
cd backend && uv run pytest tests/test_v02_backend_api.py -q
cd frontend && npm run test:smoke
```
