
import json
from pathlib import Path

from app import models
from app.core.database import Base, engine, SessionLocal
from app.models.restaurant import Restaurant
from app.models.dish import Dish


BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data" / "twiggy_genie_v1"


def load_json(filename):
    file_path = DATA_DIR / filename

    with open(file_path, "r", encoding="utf-8") as file:
        return json.load(file)


def seed_restaurants(db, restaurants):
    for restaurant_data in restaurants:
        restaurant = Restaurant(**restaurant_data)
        db.merge(restaurant)

    db.flush()
    print(f"Processed {len(restaurants)} restaurants")


def seed_dishes(db, dishes):
    for dish_data in dishes:
        dish = Dish(**dish_data)
        db.merge(dish)

    db.flush()
    print(f"Processed {len(dishes)} dishes")


def main():
    Base.metadata.create_all(bind=engine)

    restaurants = load_json("restaurants.json")
    dishes = load_json("dishes.json")

    db = SessionLocal()

    try:
        seed_restaurants(db, restaurants)
        seed_dishes(db, dishes)

        db.commit()

        restaurant_count = db.query(Restaurant).count()
        dish_count = db.query(Dish).count()

        print("\nDataset seeding completed successfully!")
        print(f"Total restaurants in database: {restaurant_count}")
        print(f"Total dishes in database: {dish_count}")

    except Exception:
        db.rollback()
        raise

    finally:
        db.close()


if __name__ == "__main__":
    main()
