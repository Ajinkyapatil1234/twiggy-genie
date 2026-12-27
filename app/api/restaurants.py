
from typing import Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.dependencies import get_current_user
from app.models.user import User
from app.services.restaurant_service import (
    search_restaurants,
    get_restaurant_menu
)


router = APIRouter(
    prefix="/api/restaurants",
    tags=["Restaurants"]
)


@router.get("/search")
def search(
    city: str,
    cuisine: Optional[str] = None,
    min_rating: Optional[float] = Query(None, ge=0, le=5),
    veg_only: bool = False,
    max_price: Optional[float] = Query(None, gt=0),
    user_lat: Optional[float] = Query(None, ge=-90, le=90),
    user_lng: Optional[float] = Query(None, ge=-180, le=180),
    max_eta: Optional[int] = Query(None, gt=0),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    restaurants = search_restaurants(
        db=db,
        city=city,
        cuisine=cuisine,
        min_rating=min_rating,
        veg_only=veg_only,
        max_price=max_price,
        user_lat=user_lat,
        user_lng=user_lng,
        max_eta=max_eta
    )

    return {
        "total": len(restaurants),
        "restaurants": restaurants
    }
@router.get("/{restaurant_id}/menu")
def get_menu(
    restaurant_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    menu = get_restaurant_menu(db, restaurant_id)

    if menu is None:
        from fastapi import HTTPException
        raise HTTPException(
            status_code=404,
            detail="Restaurant not found"
        )

    return menu
