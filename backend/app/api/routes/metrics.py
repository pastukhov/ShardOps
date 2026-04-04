from fastapi import APIRouter, Depends
from fastapi.responses import PlainTextResponse
from sqlalchemy.orm import Session

from app.api.deps import get_db_session
from app.schemas.observability import V02MetricsResponse
from app.services.observability_service import ObservabilityService


router = APIRouter(tags=["metrics"])


@router.get("/metrics", response_model=V02MetricsResponse)
def get_metrics(db: Session = Depends(get_db_session)) -> V02MetricsResponse:
    return ObservabilityService(db).get_metrics()


@router.get("/metrics/prometheus", response_class=PlainTextResponse)
def get_prometheus_metrics(db: Session = Depends(get_db_session)) -> str:
    return ObservabilityService(db).get_prometheus_metrics()
