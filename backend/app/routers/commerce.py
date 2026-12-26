
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session, joinedload
from typing import Optional
import uuid

from app.database import SessionLocal
from app.models import (
    Restaurant,
    Dish,
    CustomerOrder,
    OrderItem,
    OrderStatusHistory
)
from app.schemas.commerce import (
    CartItemRequest,
    OrderRequest,
    CancelOrderRequest
)

router = APIRouter(prefix="/api", tags=["Commerce"])

# Temporary cart storage. Orders are now stored in SQLite.
carts = {}

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def serialize_order(order):
    return {
        "order_id": order.order_id,
        "customer_name": order.customer_name,
        "delivery_address": order.delivery_address,
        "city": order.city,
        "items": [
            {
                "dish_id": item.dish_id,
                "dish_name": item.dish_name,
                "quantity": item.quantity,
                "unit_price": item.unit_price,
                "total_price": item.total_price
            }
            for item in order.items
        ],
        "total": order.total,
        "status": order.status,
        "cancellation_reason": order.cancellation_reason,
        "created_at": order.created_at.isoformat() if order.created_at else None,
        "status_history": [
                    {
                    "status": history.status,
                    "changed_at": history.changed_at.isoformat()
                    }
                    for history in sorted(
                    order.status_history,
                    key=lambda item: item.changed_at
                    )
                ]
    }


@router.get("/restaurants")
def search_restaurants(
    city: Optional[str] = None,
    cuisine: Optional[str] = None,
    veg_only: bool = False,
    exclusive_veg: bool = False,
    nonveg_available: bool = False,
    db: Session = Depends(get_db)
):
    query = db.query(Restaurant).filter(Restaurant.is_open == True)

    if city:
        query = query.filter(Restaurant.city.ilike(f"%{city}%"))

    if cuisine:
        query = query.filter(Restaurant.cuisine.ilike(f"%{cuisine}%"))

    if exclusive_veg:
        query = query.filter(
            ~Restaurant.dishes.any(Dish.veg_type != "veg")
        )
    elif nonveg_available:
        query = query.filter(
            Restaurant.dishes.any(Dish.veg_type == "nonveg")
        )
    elif veg_only:
        query = query.filter(
            Restaurant.dishes.any(Dish.veg_type == "veg")
        )

    restaurants = query.all()

    return {
        "count": len(restaurants),
        "restaurants": [
            {
                "id": r.id,
                "name": r.name,
                "city": r.city,
                "cuisine": r.cuisine,
                "rating": r.rating,
                "price_band": r.price_band
            }
            for r in restaurants
        ]
    }



@router.get("/restaurants/{restaurant_id}/menu")
def get_menu(
    restaurant_id: str,
    veg_type: Optional[str] = None,
    jain_only: bool = False,
    exclude_allergens: Optional[str] = None,
    max_price: Optional[int] = None,
    max_prep_minutes: Optional[int] = None,
    db: Session = Depends(get_db)
):
    # Find restaurant
    restaurant = db.query(Restaurant).filter(
        Restaurant.id == restaurant_id
    ).first()

    if not restaurant:
        raise HTTPException(404, "Restaurant not found")

    # Retrieve restaurant dishes
    query = db.query(Dish).filter(
        Dish.restaurant_id == restaurant_id
    )

    # Filter by vegetarian / egg / non-vegetarian
    if veg_type:
        query = query.filter(
            Dish.veg_type == veg_type.lower()
        )

    # Filter Jain-friendly dishes
    if jain_only:
        query = query.filter(
            Dish.jain_friendly == True
        )

    dishes = query.all()

    # Parse excluded allergens
    excluded = set()

    if exclude_allergens:
        excluded = {
            allergen.strip().lower()
            for allergen in exclude_allergens.split(",")
            if allergen.strip()
        }

    # Apply allergen and price filters
    filtered_dishes = []

    for dish in dishes:

        dish_allergens = {
            str(allergen).strip().lower()
            for allergen in (dish.allergens or [])
        }

        # Exclude dishes containing restricted allergens
        if excluded.intersection(dish_allergens):
            continue

        # Maximum individual dish price
        if max_price is not None and dish.price > max_price:
            continue

        # Maximum preparation time
        if (
            max_prep_minutes is not None
            and dish.prep_minutes > max_prep_minutes
        ):
            continue

        filtered_dishes.append(dish)

    return {
        "restaurant_id": restaurant.id,
        "restaurant_name": restaurant.name,
        "is_open": restaurant.is_open,
        "filters_applied": {
            "veg_type": veg_type,
            "jain_only": jain_only,
            "exclude_allergens": sorted(excluded),
            "max_price": max_price,
            "max_prep_minutes": max_prep_minutes
        },
        "dishes": [
            {
                "id": d.id,
                "name": d.name,
                "veg_type": d.veg_type,
                "jain_friendly": d.jain_friendly,
                "spice_level": d.spice_level,
                "allergens": d.allergens or [],
                "price": d.price,
                "prep_minutes": d.prep_minutes,
                "rating": d.rating
            }
            for d in filtered_dishes
        ]
    }



@router.post("/cart/items")
def add_to_cart(
    item: CartItemRequest,
    db: Session = Depends(get_db)
):
    customer_id = "demo_customer"

    # Validate quantity
    if item.quantity < 1 or item.quantity > 20:
        raise HTTPException(
            400,
            "Quantity must be between 1 and 20"
        )

    # Find dish
    dish = db.query(Dish).filter(
        Dish.id == item.dish_id
    ).first()

    if not dish:
        raise HTTPException(404, "Dish not found")

    # Verify restaurant availability
    restaurant = db.query(Restaurant).filter(
        Restaurant.id == dish.restaurant_id
    ).first()

    if not restaurant or not restaurant.is_open:
        raise HTTPException(
            400,
            "Restaurant is currently closed"
        )

    cart = carts.setdefault(customer_id, {})

    current_quantity = cart.get(item.dish_id, 0)
    new_quantity = current_quantity + item.quantity

    if new_quantity > 20:
        raise HTTPException(
            400,
            "Maximum quantity per dish is 20"
        )

    cart[item.dish_id] = new_quantity

    # Calculate updated cart total
    grand_total = 0

    for dish_id, quantity in cart.items():
        cart_dish = db.query(Dish).filter(
            Dish.id == dish_id
        ).first()

        if cart_dish:
            grand_total += cart_dish.price * quantity

    return {
        "message": "Item added to cart",
        "dish_id": dish.id,
        "dish_name": dish.name,
        "quantity": new_quantity,
        "grand_total": grand_total,
        "requires_additional_confirmation": grand_total > 2000
    }


@router.get("/cart")
def view_cart(db: Session = Depends(get_db)):
    customer_id = "demo_customer"
    cart = carts.get(customer_id, {})

    items = []
    grand_total = 0

    for dish_id, quantity in cart.items():
        dish = db.query(Dish).filter(Dish.id == dish_id).first()

        if dish:
            total = dish.price * quantity
            grand_total += total

            items.append({
                "dish_id": dish.id,
                "dish_name": dish.name,
                "quantity": quantity,
                "unit_price": dish.price,
                "total_price": total
            })

    return {"items": items, "grand_total": grand_total}



@router.post("/orders/preview")
def preview_order(
    request: OrderRequest,
    db: Session = Depends(get_db)
):
    customer_id = "demo_customer"
    cart = carts.get(customer_id, {})

    if not cart:
        raise HTTPException(400, "Your cart is empty")

    items = []
    total = 0

    for dish_id, quantity in cart.items():

        dish = db.query(Dish).filter(
            Dish.id == dish_id
        ).first()

        if not dish:
            raise HTTPException(
                404,
                f"Dish {dish_id} not found"
            )

        restaurant = db.query(Restaurant).filter(
            Restaurant.id == dish.restaurant_id
        ).first()

        if not restaurant or not restaurant.is_open:
            raise HTTPException(
                400,
                f"{dish.name}'s restaurant is currently closed"
            )

        item_total = dish.price * quantity
        total += item_total

        items.append({
            "dish_id": dish.id,
            "dish_name": dish.name,
            "quantity": quantity,
            "unit_price": dish.price,
            "total_price": item_total
        })

    requires_confirmation = total > 2000

    return {
        "customer_name": request.customer_name,
        "delivery_address": request.delivery_address,
        "city": request.city,
        "items": items,
        "total": total,
        "status": "preview_only",
        "requires_additional_confirmation": requires_confirmation,
        "message": (
            "This order exceeds ₹2,000. "
            "Please explicitly confirm before placing it."
            if requires_confirmation
            else "Review the order and confirm before placing it."
        )
    }


@router.post("/orders")
def place_order(
    request: OrderRequest,
    db: Session = Depends(get_db)
):
    customer_id = "demo_customer"
    cart = carts.get(customer_id, {})

    if not cart:
        raise HTTPException(400, "Your cart is empty")

    items = []
    total = 0

    # Validate every item before saving the order.
    for dish_id, quantity in cart.items():
        dish = db.query(Dish).filter(Dish.id == dish_id).first()

        if not dish:
            raise HTTPException(404, f"Dish {dish_id} not found")

        restaurant = db.query(Restaurant).filter(
            Restaurant.id == dish.restaurant_id
        ).first()

        if not restaurant or not restaurant.is_open:
            raise HTTPException(
                400, f"{dish.name}'s restaurant is currently closed"
            )

        item_total = dish.price * quantity
        total += item_total

        items.append({
            "dish_id": dish.id,
            "dish_name": dish.name,
            "quantity": quantity,
            "unit_price": dish.price,
            "total_price": item_total
        })

    if total > 2000 and not request.confirmed:
        raise HTTPException(
        status_code=400,
        detail=(
            "Order exceeds ₹2,000. "
            "Explicit additional confirmation is required."
        )
    )

    order_id = "ORD-" + uuid.uuid4().hex[:8].upper()

    new_order = CustomerOrder(
        order_id=order_id,
        customer_name=request.customer_name,
        delivery_address=request.delivery_address,
        city=request.city,
        total=total,
        status="confirmed"
    )
    new_order.status_history.append(
    OrderStatusHistory(status="confirmed")
)

    for item in items:
        new_order.items.append(
            OrderItem(
                dish_id=item["dish_id"],
                dish_name=item["dish_name"],
                quantity=item["quantity"],
                unit_price=item["unit_price"],
                total_price=item["total_price"]
            )
        )

    try:
        db.add(new_order)
        db.commit()
        db.refresh(new_order)

        result = serialize_order(new_order)

        # Clear cart only after successful database commit.
        carts[customer_id] = {}

        return result

    except Exception:
        db.rollback()
        raise HTTPException(500, "Could not save the order. Please try again.")


@router.get("/orders")
def order_history(db: Session = Depends(get_db)):
    orders = (
        db.query(CustomerOrder)
        .options(joinedload(CustomerOrder.items))
        .order_by(CustomerOrder.created_at.desc())
        .all()
    )

    return {
        "count": len(orders),
        "orders": [serialize_order(order) for order in orders]
    }


@router.get("/orders/{order_id}")
def track_order(
    order_id: str,
    db: Session = Depends(get_db)
):
    order = (
        db.query(CustomerOrder)
        .options(joinedload(CustomerOrder.items))
        .filter(CustomerOrder.order_id == order_id)
        .first()
    )

    if not order:
        raise HTTPException(404, "Order not found")

    return serialize_order(order)



@router.post("/orders/{order_id}/advance")
def advance_order_status(
    order_id: str,
    db: Session = Depends(get_db)
):
    order = db.query(CustomerOrder).filter(
        CustomerOrder.order_id == order_id
    ).first()

    if not order:
        raise HTTPException(404, "Order not found")

    status_flow = [
        "confirmed",
        "preparing",
        "out_for_delivery",
        "delivered"
    ]

    if order.status == "cancelled":
        raise HTTPException(
            400, "Cancelled orders cannot be advanced"
        )

    if order.status == "delivered":
        raise HTTPException(
            400, "Order has already been delivered"
        )

    current_index = status_flow.index(order.status)
    new_status = status_flow[current_index + 1]

    order.status = new_status

    order.status_history.append(
        OrderStatusHistory(status=new_status)
    )

    db.commit()
    db.refresh(order)

    return {
        "message": "Order status updated successfully",
        "order": serialize_order(order)
    }


@router.post("/orders/{order_id}/cancel")
def cancel_order(
    order_id: str,
    request: CancelOrderRequest,
    db: Session = Depends(get_db)
):
    order = (
        db.query(CustomerOrder)
        .filter(CustomerOrder.order_id == order_id)
        .first()
    )

    if not order:
        raise HTTPException(
            status_code=404,
            detail="Order not found"
        )

    if order.status != "confirmed":
        raise HTTPException(
            status_code=400,
            detail=f"Order cannot be cancelled because its current status is '{order.status}'."
        )

    order.status = "cancelled"
    order.cancellation_reason = request.reason

    order.status_history.append(
        OrderStatusHistory(status="cancelled")
    )

    db.commit()
    db.refresh(order)

    return {
        "message": "Order cancelled successfully",
        "order": serialize_order(order)
    }

