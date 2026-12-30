import asyncio
from datetime import datetime, timedelta, timezone
from decimal import Decimal

import pytest
from fastapi import HTTPException
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool


from contextlib import asynccontextmanager
from types import SimpleNamespace
from app.models.conversation import Conversation
from app.agent.agent import process_message
from app.core.database import Base
from app.models.user import User
from app.models.user_profile import UserProfile
from app.models.restaurant import Restaurant
from app.models.dish import Dish
from app.models.cart import Cart
from app.models.cart_item import CartItem
from app.models.order_confirmation import OrderConfirmation

from app.services.order_service import (
    preview_order,
    approve_high_value_order,
    place_order,
    cancel_order,
)

@pytest.fixture
def db():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )

    Base.metadata.create_all(bind=engine)

    TestingSessionLocal = sessionmaker(
        autocommit=False,
        autoflush=False,
        bind=engine,
    )

    session = TestingSessionLocal()

    try:
        yield session
    finally:
        session.close()
        Base.metadata.drop_all(bind=engine)
        engine.dispose()


@pytest.fixture
def setup_order(db):
    user_a = User(
        email="user_a@example.com",
        hashed_password="test-password",
        is_active=True,
    )

    user_b = User(
        email="user_b@example.com",
        hashed_password="test-password",
        is_active=True,
    )

    db.add_all([user_a, user_b])
    db.flush()

    profile_a = UserProfile(
        user_id=user_a.id,
        full_name="User A",
        city="Bengaluru",
        diet="veg",
        allergens=[],
        default_budget=500,
    )

    profile_b = UserProfile(
        user_id=user_b.id,
        full_name="User B",
        city="Bengaluru",
        diet="veg",
        allergens=[],
        default_budget=500,
    )

    restaurant = Restaurant(
        id="RTEST",
        name="Test Restaurant",
        city="Bengaluru",
        cuisine="South Indian",
        description="Test restaurant",
        lat=12.9716,
        lng=77.5946,
        rating=4.5,
        open_hours="09:00-22:00",
        is_open=True,
        price_band=2,
    )

    db.add_all([profile_a, profile_b, restaurant])
    db.flush()

    dishes = [
        Dish(
            id="DTEST1",
            restaurant_id="RTEST",
            name="Test Dosa",
            veg_type="veg",
            jain_friendly=True,
            spice_level=2,
            allergens=[],
            price=Decimal("1000.00"),
            prep_minutes=10,
            rating=Decimal("4.50"),
        ),
        Dish(
            id="DTEST2",
            restaurant_id="RTEST",
            name="Test Idli",
            veg_type="veg",
            jain_friendly=True,
            spice_level=1,
            allergens=[],
            price=Decimal("500.00"),
            prep_minutes=10,
            rating=Decimal("4.50"),
        ),
    ]

    db.add_all(dishes)
    db.flush()

    cart_a = Cart(user_id=user_a.id, status="active")
    cart_b = Cart(user_id=user_b.id, status="active")

    db.add_all([cart_a, cart_b])
    db.flush()

    db.add_all([
        CartItem(
            cart_id=cart_a.id,
            dish_id="DTEST1",
            quantity=2,
            unit_price=Decimal("1000.00"),
        ),
        CartItem(
            cart_id=cart_b.id,
            dish_id="DTEST2",
            quantity=4,
            unit_price=Decimal("500.00"),
        ),
    ])

    db.commit()

    return {
        "user_a": user_a,
        "user_b": user_b,
        "cart_a": cart_a,
        "cart_b": cart_b,
    }


def test_exactly_2000_does_not_require_additional_approval(db, setup_order):
    user = setup_order["user_a"]

    preview = preview_order(db, user)

    assert preview["total_amount"] == 2000.0
    assert preview["requires_additional_confirmation"] is False

    result = place_order(db, user, preview["confirmation_id"])

    assert result["status"] == "PLACED"
    assert result["total_amount"] == 2000.0


def test_above_2000_without_approval_is_rejected(db, setup_order):
    user = setup_order["user_b"]
    cart = setup_order["cart_b"]

    cart.items[0].unit_price = Decimal("500.25")
    db.commit()

    preview = preview_order(db, user)

    assert preview["total_amount"] == 2001.0
    assert preview["requires_additional_confirmation"] is True

    with pytest.raises(HTTPException) as exc:
        place_order(db, user, preview["confirmation_id"])

    assert exc.value.status_code == 400
    assert "Additional explicit approval" in exc.value.detail


def test_high_value_order_can_be_approved_and_placed(db, setup_order):
    user = setup_order["user_b"]
    cart = setup_order["cart_b"]

    cart.items[0].unit_price = Decimal("500.25")
    db.commit()

    preview = preview_order(db, user)

    approval = approve_high_value_order(
        db,
        user,
        preview["confirmation_id"],
    )

    assert approval["approved"] is True

    result = place_order(
        db,
        user,
        preview["confirmation_id"],
    )

    assert result["status"] == "PLACED"
    assert result["total_amount"] == 2001.0


def test_confirmation_cannot_be_used_by_another_user(db, setup_order):
    user_a = setup_order["user_a"]
    user_b = setup_order["user_b"]

    preview = preview_order(db, user_a)

    with pytest.raises(HTTPException) as exc:
        place_order(db, user_b, preview["confirmation_id"])

    assert exc.value.status_code == 400
    assert exc.value.detail == "Invalid confirmation ID."


def test_expired_confirmation_is_rejected(db, setup_order):
    user = setup_order["user_a"]

    preview = preview_order(db, user)

    confirmation = (
        db.query(OrderConfirmation)
        .filter_by(confirmation_id=preview["confirmation_id"])
        .first()
    )

    confirmation.expires_at = (
        datetime.now(timezone.utc) - timedelta(minutes=1)
    )

    db.commit()

    with pytest.raises(HTTPException) as exc:
        place_order(db, user, preview["confirmation_id"])

    assert exc.value.status_code == 400
    assert "expired" in exc.value.detail.lower()


def test_confirmation_cannot_be_reused(db, setup_order):
    user = setup_order["user_a"]

    preview = preview_order(db, user)

    place_order(db, user, preview["confirmation_id"])

    with pytest.raises(HTTPException) as exc:
        place_order(db, user, preview["confirmation_id"])

    assert exc.value.status_code == 400
    assert "already been used" in exc.value.detail

def test_placed_order_can_be_cancelled(db, setup_order):
    user = setup_order["user_a"]

    preview = preview_order(db, user)
    placed = place_order(db, user, preview["confirmation_id"])

    result = cancel_order(db, user, placed["order_id"])

    assert result["status"] == "CANCELLED"
    assert result["order_id"] == placed["order_id"]


def test_cancelled_order_cannot_be_cancelled_again(db, setup_order):
    user = setup_order["user_a"]

    preview = preview_order(db, user)
    placed = place_order(db, user, preview["confirmation_id"])

    cancel_order(db, user, placed["order_id"])

    with pytest.raises(HTTPException) as exc:
        cancel_order(db, user, placed["order_id"])

    assert exc.value.status_code == 400
    assert "Only orders with PLACED status" in exc.value.detail


def test_user_cannot_cancel_another_users_order(db, setup_order):
    user_a = setup_order["user_a"]
    user_b = setup_order["user_b"]

    preview = preview_order(db, user_a)
    placed = place_order(db, user_a, preview["confirmation_id"])

    with pytest.raises(HTTPException) as exc:
        cancel_order(db, user_b, placed["order_id"])

    assert exc.value.status_code == 404
    assert exc.value.detail == "Order not found."


def test_agent_handles_high_value_approval_and_order_confirmation(
    db, setup_order
):
    user = setup_order["user_b"]
    cart = setup_order["cart_b"]

    # Make the order total ₹2001.
    cart.items[0].unit_price = Decimal("500.25")
    db.commit()

    preview = preview_order(db, user)

    conversation = Conversation(
        user_id=user.id,
        session_id="test-high-value-session",
        pending_confirmation_id=preview["confirmation_id"]
    )
    db.add(conversation)
    db.commit()

    # First message: additional approval.
    approval_response = asyncio.run(process_message(
        db=db,
        user=user,
        message="Yes, I approve the additional amount",
        session_id=conversation.session_id,
        access_token="test-token"
    ))

    assert "Additional approval recorded" in approval_response["response"]
    assert "NOT been placed yet" in approval_response["response"]
    assert "order" not in approval_response

    confirmation = (
        db.query(OrderConfirmation)
        .filter_by(confirmation_id=preview["confirmation_id"])
        .first()
    )

    assert confirmation.high_value_approved is True
    assert confirmation.is_used is False

    # Second message: explicit order confirmation.
    order_response = asyncio.run(process_message(
        db=db,
        user=user,
        message="Yes, place my order",
        session_id=conversation.session_id,
        access_token="test-token"
    ))

    assert "placed successfully" in order_response["response"]
    assert order_response["order"]["status"] == "PLACED"
    assert order_response["order"]["total_amount"] == 2001.0

    db.refresh(conversation)
    assert conversation.pending_confirmation_id is None

def test_agent_processes_ordinary_message_with_pending_confirmation(
    db, setup_order, monkeypatch
):
    import mcp
    import app.agent.agent as agent_module

    user = setup_order["user_a"]
    preview = preview_order(db, user)

    conversation = Conversation(
        user_id=user.id,
        session_id="test-ordinary-message-session",
        pending_confirmation_id=preview["confirmation_id"]
    )
    db.add(conversation)
    db.commit()

    async def fake_chat_completion(messages, tools):
        agent_module.groq_client.last_finish_reason = "stop"
        return {
            "content": "I can help you with that.",
            "tool_calls": None
        }

    monkeypatch.setattr(
        agent_module.groq_client,
        "chat_completion",
        fake_chat_completion
    )

    class FakeClientSession:
        async def __aenter__(self):
            return self

        async def __aexit__(self, *args):
            return None

        async def initialize(self):
            pass

        async def list_tools(self):
            return SimpleNamespace(tools=[])

    @asynccontextmanager
    async def fake_streamablehttp_client(*args, **kwargs):
        yield None, None, None

    monkeypatch.setattr(
        mcp,
        "ClientSession",
        lambda *args, **kwargs: FakeClientSession()
    )

    import mcp.client.streamable_http

    monkeypatch.setattr(
        mcp.client.streamable_http,
        "streamablehttp_client",
        fake_streamablehttp_client
    )

    response = asyncio.run(process_message(
        db=db,
        user=user,
        message="Can you tell me about this restaurant?",
        session_id=conversation.session_id,
        access_token="test-token"
    ))

    assert response["response"] == "I can help you with that."
    assert response["metrics"]["mcp_tool_calls"] == 0

    db.refresh(conversation)
    assert conversation.pending_confirmation_id == preview["confirmation_id"]


@pytest.mark.parametrize(
    ("finish_reason", "expected_notice"),
    [
        ("stop", False),
        ("length", True),
    ],
)
def test_agent_handles_completion_limit(
    db, setup_order, monkeypatch, finish_reason, expected_notice
):
    import mcp
    import app.agent.agent as agent_module

    user = setup_order["user_a"]
    partial_content = "Here are my restaurant recommendations."

    async def fake_chat_completion(messages, tools):
        agent_module.groq_client.last_finish_reason = finish_reason
        return {
            "content": partial_content,
            "tool_calls": None,
        }

    monkeypatch.setattr(
        agent_module.groq_client,
        "chat_completion",
        fake_chat_completion,
    )

    class FakeClientSession:
        async def __aenter__(self):
            return self

        async def __aexit__(self, *args):
            return None

        async def initialize(self):
            pass

        async def list_tools(self):
            return SimpleNamespace(tools=[])

    @asynccontextmanager
    async def fake_streamablehttp_client(*args, **kwargs):
        yield None, None, None

    monkeypatch.setattr(
        mcp,
        "ClientSession",
        lambda *args, **kwargs: FakeClientSession(),
    )

    import mcp.client.streamable_http

    monkeypatch.setattr(
        mcp.client.streamable_http,
        "streamablehttp_client",
        fake_streamablehttp_client,
    )

    response = asyncio.run(process_message(
        db=db,
        user=user,
        message="Compare vegetarian restaurants.",
        access_token="test-token",
    ))

    assert partial_content in response["response"]

    if expected_notice:
        assert "response was cut short" in response["response"]
        assert "ask me to continue" in response["response"]
    else:
        assert response["response"] == partial_content
