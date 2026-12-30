
import math

from sqlalchemy.orm import Session

from app.models.restaurant import Restaurant
from app.models.dish import Dish
from app.services.cart_service import normalize_allergen


def calculate_distance(lat1, lon1, lat2, lon2):
    """Calculate distance between two coordinates using Haversine."""

    radius = 6371

    lat1, lon1, lat2, lon2 = map(
        math.radians, [lat1, lon1, lat2, lon2]
    )

    dlat = lat2 - lat1
    dlon = lon2 - lon1

    a = (
        math.sin(dlat / 2) ** 2
        + math.cos(lat1)
        * math.cos(lat2)
        * math.sin(dlon / 2) ** 2
    )

    return 2 * radius * math.asin(math.sqrt(a))


def calculate_delivery_eta(prep_minutes, distance_km):
    """Estimate delivery time using an assumed average speed of 25 km/h."""

    travel_minutes = math.ceil((distance_km / 25) * 60)

    return prep_minutes + travel_minutes


def search_restaurants(
    db: Session,
    city: str,
    cuisine: str = None,
    min_rating: float = None,
    veg_only: bool = False,
    max_price: float = None,
    user_lat: float = None,
    user_lng: float = None,
    max_eta: int = None
):
    """Search restaurants with menu, price and delivery filters."""

    query = db.query(Restaurant).filter(
        Restaurant.city.ilike(city),
        Restaurant.is_open.is_(True)
    )

    if cuisine:
        query = query.filter(
            Restaurant.cuisine.ilike(f"%{cuisine}%")
        )

    if min_rating is not None:
        query = query.filter(
            Restaurant.rating >= min_rating
        )

    restaurants = query.all()

    results = []

    for restaurant in restaurants:

        dish_query = db.query(Dish).filter(
            Dish.restaurant_id == restaurant.id
        )

        if veg_only:
            dish_query = dish_query.filter(
                Dish.veg_type == "veg"
            )

        if max_price is not None:
            dish_query = dish_query.filter(
                Dish.price <= max_price
            )

        dishes = dish_query.all()

        if not dishes:
            continue

        distance = None
        eta = None

        if user_lat is not None and user_lng is not None:

            distance = calculate_distance(
                restaurant.lat,
                restaurant.lng,
                user_lat,
                user_lng
            )

            eta = calculate_delivery_eta(
                min(d.prep_minutes for d in dishes),
                distance
            )

            if max_eta is not None and eta > max_eta:
                continue

        results.append({
            "id": restaurant.id,
            "name": restaurant.name,
            "city": restaurant.city,
            "cuisine": restaurant.cuisine,
            "rating": restaurant.rating,
            "is_open": restaurant.is_open,
            "distance_km": round(distance, 2)
                if distance is not None else None,
            "delivery_eta_minutes": eta
        })

    return results
def get_restaurant_menu(
    db: Session,
    restaurant_id: str,
    veg_only: bool = False,
    eggetarian_only: bool = False,
    exclude_allergens: list[str] | None = None,
    max_price: float = None,
    min_spice_level: int = None,
    jain_only: bool = False,
    limit: int | None = None
):
    """Retrieve restaurant details and optionally filter and limit its menu."""

    restaurant = (
        db.query(Restaurant)
        .filter(Restaurant.id == restaurant_id)
        .first()
    )

    if restaurant is None:
        return None

    query = db.query(Dish).filter(
        Dish.restaurant_id == restaurant_id
    )

    if veg_only:
        query = query.filter(Dish.veg_type == "veg")

    if eggetarian_only:
        query = query.filter(
            Dish.veg_type.in_(["veg", "egg"])
        )

    if jain_only:
        query = query.filter(Dish.jain_friendly.is_(True))

    if max_price is not None:
        query = query.filter(Dish.price <= max_price)

    if min_spice_level is not None:
        query = query.filter(
            Dish.spice_level >= min_spice_level
        )

    dishes = query.order_by(Dish.name).all()

    excluded = {
        normalize_allergen(allergen)
        for allergen in (exclude_allergens or [])
        if allergen.strip()
    }

    if excluded:
        dishes = [
            dish for dish in dishes
            if not excluded.intersection(
                normalize_allergen(str(allergen))
                for allergen in (dish.allergens or [])
            )
        ]

    total_dishes = len(dishes)

    if limit is not None:
        if limit < 1:
            raise ValueError("Menu limit must be greater than zero.")
        dishes = dishes[:limit]

    return {
        "restaurant": {
            "id": restaurant.id,
            "name": restaurant.name,
            "city": restaurant.city,
            "cuisine": restaurant.cuisine,
            "rating": restaurant.rating,
            "is_open": restaurant.is_open
        },
        "total_dishes": total_dishes,
        "returned_dishes": len(dishes),
        "dishes": [
            {
                "id": dish.id,
                "name": dish.name,
                "veg_type": dish.veg_type,
                "jain_friendly": dish.jain_friendly,
                "spice_level": dish.spice_level,
                "allergens": dish.allergens,
                "price": float(dish.price),
                "prep_minutes": dish.prep_minutes,
                "rating": float(dish.rating)
            }
            for dish in dishes
        ]
    }
