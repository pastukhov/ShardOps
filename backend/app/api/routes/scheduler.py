from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.deps import get_db_session
from app.schemas.execution import DispatchResponse
from app.services.scheduler_service import SchedulerService


router = APIRouter(prefix="/scheduler", tags=["scheduler"])


@router.post("/dispatch", response_model=DispatchResponse)
def dispatch(db: Session = Depends(get_db_session)) -> DispatchResponse:
    results = SchedulerService(db).dispatch_ready_tasks()
    return DispatchResponse(dispatched=results, count=len(results))
