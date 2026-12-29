from decimal import Decimal

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.database import Base
from app.models.restaurant import Restaurant
from app.models.dish import Dish
from app.services.restaurant_service import get_restaurant_menu


@pytest.fixture
def db():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )

    Base.metadata.create_all(bind=engine)
    TestingSessionLocal = sessionmaker(bind=engine)
    session = TestingSessionLocal()

    restaurant = Restaurant(
        id="RTEST",
        name="Test Restaurant",
        city="Bengaluru",
        cuisine="Indian",
        description="Test restaurant",
        lat=12.9716,
        lng=77.5946,
        rating=4.5,
        open_hours="09:00-22:00",
        is_open=True,
        price_band=2,
    )

    dishes = [
        Dish(
            id="DTEST1",
            restaurant_id="RTEST",
            name="Paneer Dosa",
            veg_type="veg",
            jain_friendly=True,
            spice_level=2,
            allergens=["dairy"],
            price=Decimal("150.00"),
            prep_minutes=15,
            rating=Decimal("4.50"),
        ),
        Dish(
            id="DTEST2",
            restaurant_id="RTEST",
            name="Chicken Curry",
            veg_type="non-veg",
            jain_friendly=False,
            spice_level=4,
            allergens=["dairy", "peanuts"],
            price=Decimal("250.00"),
            prep_minutes=25,
            rating=Decimal("4.30"),
        ),
        Dish(
            id="DTEST3",
            restaurant_id="RTEST",
            name="Plain Idli",
            veg_type="veg",
            jain_friendly=True,
            spice_level=1,
            allergens=[],
            price=Decimal("80.00"),
            prep_minutes=10,
            rating=Decimal("4.20"),
        ),
        Dish(
            id="DTEST4",
            restaurant_id="RTEST",
            name="Spicy Veg Biryani",
            veg_type="veg",
            jain_friendly=False,
            spice_level=5,
            allergens=["soy"],
            price=Decimal("200.00"),
            prep_minutes=20,
            rating=Decimal("4.60"),
        ),
    ]

    session.add(restaurant)
    session.add_all(dishes)
    session.commit()

    try:
        yield session
    finally:
        session.close()
        Base.metadata.drop_all(bind=engine)
        engine.dispose()


def test_unfiltered_menu_returns_all_dishes(db):
    result = get_restaurant_menu(db, "RTEST")

    assert result["total_dishes"] == 4
    assert len(result["dishes"]) == 4
    assert all("allergens" in dish for dish in result["dishes"])


def test_veg_filter_excludes_non_vegetarian_dishes(db):
    result = get_restaurant_menu(db, "RTEST", veg_only=True)

    assert result["total_dishes"] == 3
    assert all(dish["veg_type"] == "veg" for dish in result["dishes"])


def test_allergen_filter_excludes_matching_dishes_case_insensitively(db):
    result = get_restaurant_menu(
        db,
        "RTEST",
        exclude_allergens=["PEANUTS"],
    )

    dish_ids = {dish["id"] for dish in result["dishes"]}

    assert result["total_dishes"] == 3
    assert "DTEST2" not in dish_ids


def test_combined_filters_return_only_matching_dishes(db):
    result = get_restaurant_menu(
        db,
        "RTEST",
        veg_only=True,
        exclude_allergens=["soy"],
        max_price=Decimal("150.00"),
        min_spice_level=2,
        jain_only=True,
    )

    assert result["total_dishes"] == 1
    assert result["dishes"][0]["id"] == "DTEST1"


def test_jain_filter_returns_only_jain_friendly_dishes(db):
    result = get_restaurant_menu(db, "RTEST", jain_only=True)

    assert result["total_dishes"] == 2
    assert all(dish["jain_friendly"] for dish in result["dishes"])


def test_missing_restaurant_returns_none(db):
    assert get_restaurant_menu(db, "UNKNOWN") is None
