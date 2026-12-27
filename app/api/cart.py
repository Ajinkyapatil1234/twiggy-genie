from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.dependencies import get_current_user
from app.models.user import User
from app.services.cart_service import add_item_to_cart, view_cart

router = APIRouter(prefix="/api/cart", tags=["Cart"])


class AddCartItemRequest(BaseModel):
    dish_id: str
    quantity: int = Field(default=1, ge=1)


@router.post("/items")
def add_item(
    data: AddCartItemRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    add_item_to_cart(
        db=db,
        user=current_user,
        dish_id=data.dish_id,
        quantity=data.quantity
    )

    return view_cart(db, current_user)


@router.get("")
def get_cart(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    return view_cart(db, current_user)
