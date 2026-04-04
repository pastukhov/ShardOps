from fastapi import APIRouter

from app.api.routes.demo import router as demo_router
from app.api.routes.approvals import router as approvals_router
from app.api.routes.agents import router as agents_router
from app.api.routes.artifacts import router as artifacts_router
from app.api.routes.deliveries import router as deliveries_router
from app.api.routes.execution import router as execution_router
from app.api.routes.execution_profiles import router as execution_profiles_router
from app.api.routes.goals import router as goals_router
from app.api.routes.observability import router as observability_router
from app.api.routes.metrics import router as metrics_router
from app.api.routes.projects import router as projects_router
from app.api.routes.repositories import router as repositories_router
from app.api.routes.scheduler import router as scheduler_router
from app.api.routes.tasks import router as tasks_router
from app.api.routes.workspaces import router as workspaces_router


api_router = APIRouter(prefix="/api")
api_router.include_router(projects_router)
api_router.include_router(repositories_router)
api_router.include_router(agents_router)
api_router.include_router(goals_router)
api_router.include_router(tasks_router)
api_router.include_router(execution_router)
api_router.include_router(execution_profiles_router)
api_router.include_router(artifacts_router)
api_router.include_router(deliveries_router)
api_router.include_router(workspaces_router)
api_router.include_router(scheduler_router)
api_router.include_router(approvals_router)
api_router.include_router(demo_router)
api_router.include_router(observability_router)
api_router.include_router(metrics_router)
