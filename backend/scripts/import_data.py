import json
import sys
from pathlib import Path

from sqlalchemy.orm import Session

# Add backend directory to Python import path
BACKEND_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND_DIR))

from app.database import Base, engine, SessionLocal
from app.models import Restaurant, Dish


# Locate project directories
PROJECT_ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = PROJECT_ROOT / "data" / "raw"
RESTAURANTS_FILE = DATA_DIR / "restaurants.json"
DISHES_FILE = DATA_DIR / "dishes.json"


def load_json(file_path: Path):
    """Read and return JSON data."""

    if not file_path.exists():
        raise FileNotFoundError(
            f"Dataset not found: {file_path}"
        )

    with open(file_path, "r", encoding="utf-8") as file:
        return json.load(file)


def validate_data(restaurants, dishes):
    """Validate records before importing."""

    restaurant_ids = [r["id"] for r in restaurants]
    dish_ids = [d["id"] for d in dishes]

    if len(restaurant_ids) != len(set(restaurant_ids)):
        raise ValueError("Duplicate restaurant IDs found")

    if len(dish_ids) != len(set(dish_ids)):
        raise ValueError("Duplicate dish IDs found")

    known_restaurants = set(restaurant_ids)

    for dish in dishes:
        if dish["restaurant_id"] not in known_restaurants:
            raise ValueError(
                f"Unknown restaurant reference in {dish['id']}"
            )

    print("Dataset validation successful.")


def import_data():
    """Import restaurants and dishes into SQLite."""

    restaurants = load_json(RESTAURANTS_FILE)
    dishes = load_json(DISHES_FILE)

    validate_data(restaurants, dishes)

    # Create tables
    Base.metadata.create_all(bind=engine)

    db: Session = SessionLocal()

    try:

        # Import restaurants first
        restaurant_objects = [
            Restaurant(**restaurant)
            for restaurant in restaurants
        ]

        db.add_all(restaurant_objects)
        db.flush()

        # Import dishes after restaurants
        dish_objects = [
            Dish(**dish)
            for dish in dishes
        ]

        db.add_all(dish_objects)

        db.commit()

        print("\nImport completed successfully!")
        print(f"Restaurants imported: {len(restaurant_objects)}")
        print(f"Dishes imported: {len(dish_objects)}")

    except Exception:
        db.rollback()
        raise

    finally:
        db.close()


if __name__ == "__main__":
    import_data()
