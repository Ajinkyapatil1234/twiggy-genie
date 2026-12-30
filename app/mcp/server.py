
from typing import Optional

from mcp.server.fastmcp import FastMCP
from mcp.server.auth.settings import AuthSettings
from mcp.server.auth.middleware.auth_context import get_access_token
from pydantic import AnyHttpUrl

from app.mcp.auth import JWTTokenVerifier
from app.core.database import SessionLocal
from app.models.user import User
from app.models.order import Order

from app.services.restaurant_service import (
    search_restaurants as search_restaurants_service,
    get_restaurant_menu
)

from app.services.cart_service import (
    add_item_to_cart,
    view_cart as view_cart_service
)

from app.services.order_service import (
    preview_order as preview_order_service,
    approve_high_value_order as approve_high_value_order_service,
    place_order as place_order_service,
    track_order as track_order_service,
    cancel_order as cancel_order_service
)

mcp = FastMCP(
    name="Twiggy Genie MCP Server",
    instructions=(
        "Twiggy Genie commerce tools. "
        "Use these tools to search restaurants, retrieve menus, "
        "manage carts, preview orders, place confirmed orders, "
        "track orders, and cancel orders. "
        "Never place an order without explicit user confirmation."
    ),
    host="0.0.0.0",
    port=8001,
    streamable_http_path="/mcp",
    stateless_http=True,
    token_verifier=JWTTokenVerifier(),
    auth=AuthSettings(
        issuer_url=AnyHttpUrl("http://localhost:8000"),
        resource_server_url=None
    )
)


def get_mcp_user() -> User:
    """Resolve the authenticated user from the verified MCP bearer token."""

    access_token = get_access_token()

    if access_token is None or not access_token.subject:
        raise ValueError("Authentication required.")

    user_id = int(access_token.subject)
    db = SessionLocal()

    try:
        user = (
            db.query(User)
            .filter(
                User.id == user_id,
                User.is_active.is_(True)
            )
            .first()
        )

        if user is None:
            raise ValueError("Authenticated user not found.")

        if user.profile is not None:
            _ = user.profile.id

        db.expunge(user)
        return user

    finally:
        db.close()


@mcp.tool()
def search_restaurants(
    city: str,
    cuisine: Optional[str] = None,
    min_rating: Optional[float] = None,
    veg_only: bool = False,
    max_price: Optional[float] = None,
    user_lat: Optional[float] = None,
    user_lng: Optional[float] = None,
    max_eta: Optional[int] = None
) -> dict:
    """Search restaurants using cuisine, rating, diet, price and ETA filters."""

    user = get_mcp_user()
    db = SessionLocal()

    try:
        results = search_restaurants_service(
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
            "total": len(results),
            "restaurants": results
        }

    finally:
        db.close()


@mcp.tool()
def get_menu(
    restaurant_id: str,
    veg_only: bool = False,
    eggetarian_only: bool = False,
    exclude_allergens: list[str] | None = None,
    max_price: float = None,
    min_spice_level: int = None,
    jain_only: bool = False,
    limit: int = 8
) -> dict:
    """Retrieve a filtered restaurant menu, returning up to eight dishes by default."""

    get_mcp_user()
    limit = min(limit, 8)
    db = SessionLocal()

    try:
        menu = get_restaurant_menu(
            db=db,
            restaurant_id=restaurant_id,
            veg_only=veg_only,
            eggetarian_only=eggetarian_only,
            exclude_allergens=exclude_allergens,
            max_price=max_price,
            min_spice_level=min_spice_level,
            jain_only=jain_only,
            limit=limit
        )

        if menu is None:
            return {"error": "Restaurant not found."}

        return menu

    finally:
        db.close()


@mcp.tool()
def add_to_cart(
    dish_id: str,
    quantity: int = 1
) -> dict:
    """Add a dish with diet and allergen validation."""

    user = get_mcp_user()
    db = SessionLocal()

    try:
        add_item_to_cart(
            db=db,
            user=user,
            dish_id=dish_id,
            quantity=quantity
        )

        return view_cart_service(db, user)

    finally:
        db.close()


@mcp.tool()
def view_cart() -> dict:
    """View the authenticated user's active cart."""

    user = get_mcp_user()
    db = SessionLocal()

    try:
        return view_cart_service(db, user)

    finally:
        db.close()


@mcp.tool()
def preview_order() -> dict:
    """Validate the cart and generate an expiring confirmation."""

    user = get_mcp_user()
    db = SessionLocal()

    try:
        return preview_order_service(db, user)

    finally:
        db.close()

@mcp.tool()
def approve_high_value_order(confirmation_id: str) -> dict:
    """Record explicit user approval for an order above ₹2000."""

    user = get_mcp_user()
    db = SessionLocal()

    try:
        return approve_high_value_order_service(
            db=db,
            user=user,
            confirmation_id=confirmation_id
        )

    finally:
        db.close()


@mcp.tool()
def place_order(confirmation_id: str) -> dict:
    """Place an order using a valid confirmation ID."""

    user = get_mcp_user()
    db = SessionLocal()

    try:
        return place_order_service(
            db=db,
            user=user,
            confirmation_id=confirmation_id
        )

    finally:
        db.close()


@mcp.tool()
def track_order(order_id: int) -> dict:
    """Track the authenticated user's order."""

    user = get_mcp_user()
    db = SessionLocal()

    try:
        return track_order_service(
            db=db,
            user=user,
            order_id=order_id
        )

    finally:
        db.close()


@mcp.tool()
def cancel_order(order_id: int) -> dict:
    """Cancel an order only while its status is PLACED."""

    user = get_mcp_user()
    db = SessionLocal()

    try:
        return cancel_order_service(
            db=db,
            user=user,
            order_id=order_id
        )

    finally:
        db.close()
