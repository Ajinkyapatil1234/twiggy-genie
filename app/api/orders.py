
from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.dependencies import get_current_user
from app.models.user import User
from app.services.order_service import (
    preview_order,
    approve_high_value_order,
    place_order,
    track_order,
    advance_order_status
)

router = APIRouter(prefix="/api/orders", tags=["Orders"])


class ConfirmationRequest(BaseModel):
    confirmation_id: str = Field(min_length=1)


@router.post("/preview")
def create_order_preview(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    return preview_order(db, current_user)


@router.post("/approve")
def approve_order(
    data: ConfirmationRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    return approve_high_value_order(
        db=db,
        user=current_user,
        confirmation_id=data.confirmation_id
    )


@router.post("/place")
def submit_order(
    data: ConfirmationRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    return place_order(
        db=db,
        user=current_user,
        confirmation_id=data.confirmation_id
    )


@router.get("/{order_id}/track")
def get_order_tracking(
    order_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    return track_order(db, current_user, order_id)


@router.post("/{order_id}/advance")
def advance_order(
    order_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    return advance_order_status(db, current_user, order_id)
