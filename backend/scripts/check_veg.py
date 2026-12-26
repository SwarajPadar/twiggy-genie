
from sqlalchemy import func
from app.database import SessionLocal
from app.models import Restaurant, Dish

db = SessionLocal()

try:
    results = (
        db.query(
            Restaurant.id,
            Restaurant.name,
            Dish.veg_type,
            func.count(Dish.id)
        )
        .join(Dish, Restaurant.id == Dish.restaurant_id)
        .filter(Restaurant.city == "Pune")
        .group_by(Restaurant.id, Restaurant.name, Dish.veg_type)
        .order_by(Restaurant.id)
        .all()
    )

    print("PUNE RESTAURANT MENU COMPOSITION")
    print("--------------------------------")

    for restaurant_id, name, veg_type, count in results:
        print(f"{restaurant_id} | {name} | {veg_type}: {count}")

finally:
    db.close()
