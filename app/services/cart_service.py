from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.models.cart import Cart
from app.models.cart_item import CartItem
from app.models.dish import Dish
from app.models.user import User


def get_or_create_active_cart(db: Session, user: User):
    """Retrieve the user's active cart or create one."""

    cart = (
        db.query(Cart)
        .filter(
            Cart.user_id == user.id,
            Cart.status == "active"
        )
        .first()
    )

    if cart is None:
        cart = Cart(user_id=user.id, status="active")
        db.add(cart)
        db.commit()
        db.refresh(cart)

    return cart


def normalize_allergen(allergen: str) -> str:
    value = allergen.strip().lower()
    aliases = {
        "peanuts": "peanut",
    }
    return aliases.get(value, value)


def validate_dish_for_user(dish: Dish, user: User):
    """Enforce dietary and allergen restrictions."""

    profile = user.profile

    if profile.diet == "veg" and dish.veg_type != "veg":
        raise HTTPException(
            status_code=400,
            detail="This dish does not meet your vegetarian preference."
        )

    if profile.diet == "jain" and not dish.jain_friendly:
        raise HTTPException(
            status_code=400,
            detail="This dish is not Jain-friendly."
        )

    if profile.diet == "eggetarian" and dish.veg_type == "nonveg":
        raise HTTPException(
            status_code=400,
            detail="Non-vegetarian dishes are not allowed for your diet."
        )

    user_allergens = {
        normalize_allergen(allergen)
        for allergen in (profile.allergens or [])
    }
    dish_allergens = {
        normalize_allergen(allergen)
        for allergen in (dish.allergens or [])
    }

    conflicts = user_allergens.intersection(dish_allergens)

    if conflicts:
        raise HTTPException(
            status_code=400,
            detail=f"Dish contains your allergen(s): {', '.join(sorted(conflicts))}"
        )


def add_item_to_cart(
    db: Session,
    user: User,
    dish_id: str,
    quantity: int = 1
):
    """Add a validated dish to the user's active cart."""

    if quantity < 1:
        raise HTTPException(
            status_code=400,
            detail="Quantity must be at least 1."
        )

    dish = db.query(Dish).filter(Dish.id == dish_id).first()

    if dish is None:
        raise HTTPException(
            status_code=404,
            detail="Dish not found."
        )

    validate_dish_for_user(dish, user)

    if not dish.restaurant.is_open:
        raise HTTPException(
            status_code=400,
            detail="This restaurant is currently closed."
        )

    cart = get_or_create_active_cart(db, user)

    existing_items = (
        db.query(CartItem)
        .filter(CartItem.cart_id == cart.id)
        .all()
    )

    if existing_items:
        existing_restaurant_ids = {
            item.dish.restaurant_id for item in existing_items
        }

        if dish.restaurant_id not in existing_restaurant_ids:
            raise HTTPException(
                status_code=400,
                detail="A cart can contain dishes from only one restaurant."
            )

    cart_item = (
        db.query(CartItem)
        .filter(
            CartItem.cart_id == cart.id,
            CartItem.dish_id == dish_id
        )
        .first()
    )

    if cart_item:
        cart_item.quantity += quantity
    else:
        cart_item = CartItem(
            cart_id=cart.id,
            dish_id=dish.id,
            quantity=quantity,
            unit_price=dish.price
        )
        db.add(cart_item)

    db.commit()
    db.refresh(cart)

    return cart

def view_cart(db: Session, user: User):
    """Return the active cart with items and calculated total."""

    cart = get_or_create_active_cart(db, user)

    items = (
        db.query(CartItem)
        .filter(CartItem.cart_id == cart.id)
        .all()
    )

    cart_items = []
    total_amount = 0

    for item in items:
        subtotal = item.unit_price * item.quantity
        total_amount += subtotal

        cart_items.append({
            "dish_id": item.dish.id,
            "dish_name": item.dish.name,
            "quantity": item.quantity,
            "unit_price": float(item.unit_price),
            "subtotal": float(subtotal)
        })

    return {
        "cart_id": cart.id,
        "status": cart.status,
        "restaurant": (
            {
                "id": items[0].dish.restaurant.id,
                "name": items[0].dish.restaurant.name
            }
            if items else None
        ),
        "items": cart_items,
        "total_items": sum(item.quantity for item in items),
        "total_amount": float(total_amount)
    }
