from fastapi import APIRouter

from app.api.routes.demo import router as demo_router
from app.api.routes.approvals import router as approvals_router
from app.api.routes.execution import router as execution_router
from app.api.routes.goals import router as goals_router
from app.api.routes.observability import router as observability_router
from app.api.routes.tasks import router as tasks_router


api_router = APIRouter(prefix="/api")
api_router.include_router(goals_router)
api_router.include_router(tasks_router)
api_router.include_router(execution_router)
api_router.include_router(approvals_router)
api_router.include_router(demo_router)
api_router.include_router(observability_router)
