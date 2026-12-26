
from sqlalchemy import func

from app.database import SessionLocal
from app.models import Restaurant, Dish


db = SessionLocal()

try:
    restaurant_count = db.query(
        func.count(Restaurant.id)
    ).scalar()

    dish_count = db.query(
        func.count(Dish.id)
    ).scalar()

    print("DATABASE VERIFICATION")
    print("---------------------")

    print("Restaurants:", restaurant_count)
    print("Dishes:", dish_count)

    # Check a specific restaurant
    restaurant = db.query(Restaurant).filter(
        Restaurant.id == "R001"
    ).first()

    if restaurant:
        print("\nRestaurant:", restaurant.name)
        print("City:", restaurant.city)
        print("Dish count:", len(restaurant.dishes))

    # Check a specific dish
    dish = db.query(Dish).filter(
        Dish.id == "D0001"
    ).first()

    if dish:
        print("\nDish:", dish.name)
        print("Restaurant ID:", dish.restaurant_id)
        print("Price:", dish.price)

finally:
    db.close()
