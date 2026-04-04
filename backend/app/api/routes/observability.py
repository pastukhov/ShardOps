from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.deps import get_db_session
from app.schemas.observability import ObservabilityMetricsResponse, V02MetricsResponse
from app.services.observability_service import ObservabilityService


router = APIRouter(prefix="/observability", tags=["observability"])


@router.get("/metrics", response_model=ObservabilityMetricsResponse)
def get_observability_metrics(
    db: Session = Depends(get_db_session),
) -> ObservabilityMetricsResponse:
    return ObservabilityService(db).snapshot()


@router.get("/metrics/summary", response_model=V02MetricsResponse)
def get_metrics_summary(
    db: Session = Depends(get_db_session),
) -> V02MetricsResponse:
    return ObservabilityService(db).get_metrics()
