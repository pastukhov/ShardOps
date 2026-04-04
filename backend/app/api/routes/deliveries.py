import uuid

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.api.deps import get_db_session
from app.schemas.delivery import (
    DeliveryCreate,
    DeliveryListResponse,
    DeliveryResponse,
    DeliveryReviewRequest,
)
from app.services.delivery_service import DeliveryService


router = APIRouter(prefix="/deliveries", tags=["deliveries"])


@router.get("", response_model=DeliveryListResponse)
def list_deliveries(
    run_id: uuid.UUID | None = Query(default=None),
    repository_id: uuid.UUID | None = Query(default=None),
    status_filter: str | None = Query(default=None, alias="status"),
    db: Session = Depends(get_db_session),
) -> DeliveryListResponse:
    items, total = DeliveryService(db).list_deliveries(
        run_id=run_id,
        repository_id=repository_id,
        status=status_filter,
    )
    return DeliveryListResponse(items=items, total=total)


@router.get("/{delivery_id}", response_model=DeliveryResponse)
def get_delivery(delivery_id: uuid.UUID, db: Session = Depends(get_db_session)) -> DeliveryResponse:
    return DeliveryService(db).get_delivery(delivery_id)


@router.post("", response_model=DeliveryResponse, status_code=status.HTTP_201_CREATED)
def prepare_delivery(
    payload: DeliveryCreate,
    db: Session = Depends(get_db_session),
) -> DeliveryResponse:
    return DeliveryService(db).prepare_delivery(payload)


@router.post("/{delivery_id}/review", response_model=DeliveryResponse)
def review_delivery(
    delivery_id: uuid.UUID,
    payload: DeliveryReviewRequest,
    db: Session = Depends(get_db_session),
) -> DeliveryResponse:
    return DeliveryService(db).mark_reviewed(delivery_id, payload)


@router.post("/{delivery_id}/approve", response_model=DeliveryResponse)
def approve_delivery(
    delivery_id: uuid.UUID,
    payload: DeliveryReviewRequest,
    db: Session = Depends(get_db_session),
) -> DeliveryResponse:
    return DeliveryService(db).approve_delivery(delivery_id, payload)


@router.post("/{delivery_id}/reject", response_model=DeliveryResponse)
def reject_delivery(
    delivery_id: uuid.UUID,
    payload: DeliveryReviewRequest,
    db: Session = Depends(get_db_session),
) -> DeliveryResponse:
    return DeliveryService(db).reject_delivery(delivery_id, payload)
