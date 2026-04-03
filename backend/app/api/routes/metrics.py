from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.deps import get_db_session
from app.schemas.observability import V02MetricsResponse
from app.services.observability_service import ObservabilityService


router = APIRouter(tags=["metrics"])


@router.get("/metrics", response_model=V02MetricsResponse)
def get_metrics(db: Session = Depends(get_db_session)) -> V02MetricsResponse:
    return ObservabilityService(db).get_metrics()
