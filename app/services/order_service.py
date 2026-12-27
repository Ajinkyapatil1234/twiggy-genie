import hashlib
import json
from uuid import uuid4
from datetime import datetime, timedelta, timezone

from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.models.order import Order
from app.models.order_item import OrderItem
from app.models.cart import Cart
from app.models.cart_item import CartItem
from app.models.order_confirmation import OrderConfirmation
from app.models.user import User
from app.services.cart_service import validate_dish_for_user


HIGH_VALUE_THRESHOLD = 2000


def generate_cart_snapshot(items):
    """Generate a SHA-256 fingerprint of the cart contents."""

    snapshot_data = sorted(
        [
            {
                "dish_id": item.dish_id,
                "quantity": item.quantity,
                "unit_price": str(item.unit_price)
            }
            for item in items
        ],
        key=lambda item: item["dish_id"]
    )

    snapshot_json = json.dumps(
        snapshot_data,
        sort_keys=True,
        separators=(",", ":")
    )

    return hashlib.sha256(snapshot_json.encode("utf-8")).hexdigest()


def get_valid_confirmation(db, user, confirmation_id):
    """Validate confirmation ownership, expiry, cart and snapshot."""

    confirmation = (
        db.query(OrderConfirmation)
        .filter(
            OrderConfirmation.confirmation_id == confirmation_id,
            OrderConfirmation.user_id == user.id
        )
        .with_for_update()
        .first()
    )

    if confirmation is None:
        raise HTTPException(
            status_code=400,
            detail="Invalid confirmation ID."
        )

    if confirmation.is_used:
        raise HTTPException(
            status_code=400,
            detail="This confirmation has already been used."
        )

    now = datetime.now(timezone.utc)
    expires_at = confirmation.expires_at

    if expires_at.tzinfo is None:
        expires_at = expires_at.replace(tzinfo=timezone.utc)

    if now >= expires_at:
        raise HTTPException(
            status_code=400,
            detail="Confirmation has expired. Please preview your order again."
        )

    cart = (
        db.query(Cart)
        .filter(
            Cart.id == confirmation.cart_id,
            Cart.user_id == user.id,
            Cart.status == "active"
        )
        .first()
    )

    if cart is None:
        raise HTTPException(
            status_code=400,
            detail="The confirmed cart is no longer active."
        )

    items = (
        db.query(CartItem)
        .filter(CartItem.cart_id == cart.id)
        .all()
    )

    if not items:
        raise HTTPException(
            status_code=400,
            detail="The cart is empty."
        )

    current_snapshot = generate_cart_snapshot(items)

    if current_snapshot != confirmation.cart_snapshot:
        raise HTTPException(
            status_code=400,
            detail="Cart has changed since preview. Please preview again."
        )

    total_amount = sum(
        item.unit_price * item.quantity for item in items
    )

    if total_amount != confirmation.total_amount:
        raise HTTPException(
            status_code=400,
            detail="Order total has changed. Please preview again."
        )

    return confirmation, cart, items


def preview_order(db: Session, user: User):
    """Validate the cart and create an expiring order confirmation."""

    cart = (
        db.query(Cart)
        .filter(
            Cart.user_id == user.id,
            Cart.status == "active"
        )
        .first()
    )

    if cart is None:
        raise HTTPException(
            status_code=400,
            detail="No active cart found."
        )

    items = (
        db.query(CartItem)
        .filter(CartItem.cart_id == cart.id)
        .all()
    )

    if not items:
        raise HTTPException(
            status_code=400,
            detail="Your cart is empty."
        )

    restaurant = items[0].dish.restaurant

    if not restaurant.is_open:
        raise HTTPException(
            status_code=400,
            detail="This restaurant is currently closed."
        )

    total_amount = 0
    preview_items = []

    for item in items:
        validate_dish_for_user(item.dish, user)

        subtotal = item.unit_price * item.quantity
        total_amount += subtotal

        preview_items.append({
            "dish_id": item.dish.id,
            "dish_name": item.dish.name,
            "quantity": item.quantity,
            "unit_price": float(item.unit_price),
            "subtotal": float(subtotal)
        })

    requires_additional_confirmation = (
        total_amount > HIGH_VALUE_THRESHOLD
    )

    confirmation_id = str(uuid4())
    expires_at = datetime.now(timezone.utc) + timedelta(minutes=5)

    cart_snapshot = generate_cart_snapshot(items)

    confirmation = OrderConfirmation(
        confirmation_id=confirmation_id,
        user_id=user.id,
        cart_id=cart.id,
        cart_snapshot=cart_snapshot,
        total_amount=total_amount,
        expires_at=expires_at,
        is_used=False,
        high_value_approved=False
    )

    db.add(confirmation)
    db.commit()

    return {
        "confirmation_id": confirmation_id,
        "expires_at": expires_at.isoformat(),
        "restaurant": restaurant.name,
        "items": preview_items,
        "total_items": sum(item.quantity for item in items),
        "total_amount": float(total_amount),
        "requires_additional_confirmation": requires_additional_confirmation,
        "additional_confirmation_message": (
            f"Your order exceeds ₹{HIGH_VALUE_THRESHOLD}. "
            "Explicit additional approval is required."
            if requires_additional_confirmation else None
        ),
        "message": (
            "Review your order. Explicit confirmation is required before placing it."
        )
    }


def approve_high_value_order(
    db: Session,
    user: User,
    confirmation_id: str
):
    """Record explicit approval for a high-value order."""

    try:
        confirmation, cart, items = get_valid_confirmation(
            db, user, confirmation_id
        )

        if confirmation.total_amount <= HIGH_VALUE_THRESHOLD:
            raise HTTPException(
                status_code=400,
                detail="Additional approval is only required for orders above ₹2000."
            )

        if confirmation.high_value_approved:
            raise HTTPException(
                status_code=400,
                detail="This high-value order has already been approved."
            )

        restaurant = items[0].dish.restaurant

        if not restaurant.is_open:
            raise HTTPException(
                status_code=400,
                detail="Restaurant is currently closed."
            )

        for item in items:
            validate_dish_for_user(item.dish, user)

        confirmation.high_value_approved = True
        db.commit()

        return {
            "confirmation_id": confirmation.confirmation_id,
            "approved": True,
            "total_amount": float(confirmation.total_amount),
            "message": (
                "High-value order approved. You may now place the order."
            )
        }

    except Exception:
        db.rollback()
        raise


def place_order(
    db: Session,
    user: User,
    confirmation_id: str
):
    """Place an order using a valid, approved confirmation."""

    try:
        confirmation, cart, items = get_valid_confirmation(
            db, user, confirmation_id
        )

        if confirmation.total_amount > HIGH_VALUE_THRESHOLD:
            if not confirmation.high_value_approved:
                raise HTTPException(
                    status_code=400,
                    detail=(
                        "Additional explicit approval is required "
                        "for orders above ₹2000."
                    )
                )

        restaurant = items[0].dish.restaurant

        if not restaurant.is_open:
            raise HTTPException(
                status_code=400,
                detail="Restaurant is currently closed."
            )

        for item in items:
            validate_dish_for_user(item.dish, user)

        profile = user.profile

        order = Order(
            user_id=user.id,
            restaurant_id=restaurant.id,
            status="PLACED",
            total_amount=confirmation.total_amount,
            delivery_address=(
                profile.address
                or f"Evaluation address, {profile.city}"
            )
        )

        db.add(order)
        db.flush()

        for item in items:
            subtotal = item.unit_price * item.quantity

            order_item = OrderItem(
                order_id=order.id,
                dish_id=item.dish_id,
                dish_name=item.dish.name,
                quantity=item.quantity,
                unit_price=item.unit_price,
                subtotal=subtotal
            )

            db.add(order_item)

        confirmation.is_used = True
        cart.status = "ordered"

        db.commit()
        db.refresh(order)

        return {
            "order_id": order.id,
            "status": order.status,
            "restaurant": restaurant.name,
            "total_amount": float(order.total_amount),
            "delivery_address": order.delivery_address,
            "message": "Order placed successfully."
        }

    except Exception:
        db.rollback()
        raise


def track_order(db: Session, user: User, order_id: int):
    """Return the current status of a user's order."""

    order = (
        db.query(Order)
        .filter(
            Order.id == order_id,
            Order.user_id == user.id
        )
        .first()
    )

    if order is None:
        raise HTTPException(
            status_code=404,
            detail="Order not found."
        )

    return {
        "order_id": order.id,
        "status": order.status,
        "restaurant": order.restaurant.name,
        "total_amount": float(order.total_amount),
        "delivery_address": order.delivery_address
    }


def advance_order_status(db: Session, user: User, order_id: int):
    """Advance an order by one lifecycle stage."""

    statuses = [
        "PLACED",
        "ACCEPTED",
        "PREPARING",
        "OUT_FOR_DELIVERY",
        "DELIVERED"
    ]

    order = (
        db.query(Order)
        .filter(
            Order.id == order_id,
            Order.user_id == user.id
        )
        .first()
    )

    if order is None:
        raise HTTPException(
            status_code=404,
            detail="Order not found."
        )

    current_index = statuses.index(order.status)

    if current_index == len(statuses) - 1:
        return {
            "order_id": order.id,
            "status": order.status,
            "message": "Order is already delivered."
        }

    order.status = statuses[current_index + 1]
    db.commit()
    db.refresh(order)

    return {
        "order_id": order.id,
        "status": order.status,
        "message": "Order status updated successfully."
    }
def cancel_order(db: Session, user: User, order_id: int):
    """Cancel an order only while its status is PLACED."""

    order = (
        db.query(Order)
        .filter(
            Order.id == order_id,
            Order.user_id == user.id
        )
        .first()
    )

    if order is None:
        raise HTTPException(
            status_code=404,
            detail="Order not found."
        )

    if order.status != "PLACED":
        raise HTTPException(
            status_code=400,
            detail="Only orders with PLACED status can be cancelled."
        )

    order.status = "CANCELLED"

    try:
        db.commit()
        db.refresh(order)
    except Exception:
        db.rollback()
        raise

    return {
        "message": "Order cancelled successfully.",
        "order_id": order.id,
        "status": order.status
    }
