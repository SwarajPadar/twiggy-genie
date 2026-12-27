from fastapi import APIRouter, Depends, HTTPException, Header
import os
import hmac
import math
from httpcore import request
from sqlalchemy.orm import Session, joinedload
from typing import Optional
import uuid
import hashlib
import json
from datetime import datetime, timedelta

from app.database import SessionLocal
from app.schemas.commerce import (
    CartItemRequest,
    PreviewOrderRequest,
    OrderRequest,
    CancelOrderRequest
)
from app.models import (
    Restaurant,
    Dish,
    User,
    Cart,
    CartItem,
    CustomerOrder,
    OrderItem,
    OrderStatusHistory,
    OrderConfirmation
)

from app.routers.auth import get_current_user
router = APIRouter(prefix="/api", tags=["Commerce"])

# Delivery ETA assumptions (estimates, not live traffic data)
AVERAGE_DELIVERY_SPEED_KMPH = 20
ROAD_DISTANCE_FACTOR = 1.3


def calculate_delivery_eta(
    prep_minutes,
    restaurant_lat,
    restaurant_lng,
    delivery_lat,
    delivery_lng
):
    """
    Calculate estimated delivery time:
    food preparation + estimated travel time.
    """

    # Coordinates and preparation time are required.
    if (
        prep_minutes is None
        or restaurant_lat is None
        or restaurant_lng is None
        or delivery_lat is None
        or delivery_lng is None
    ):
        return None

    # Convert coordinates to radians.
    lat1 = math.radians(restaurant_lat)
    lon1 = math.radians(restaurant_lng)
    lat2 = math.radians(delivery_lat)
    lon2 = math.radians(delivery_lng)

    # Haversine formula: straight-line distance.
    delta_lat = lat2 - lat1
    delta_lon = lon2 - lon1

    a = (
        math.sin(delta_lat / 2) ** 2
        + math.cos(lat1)
        * math.cos(lat2)
        * math.sin(delta_lon / 2) ** 2
    )

    a = min(1.0, max(0.0, a))

    earth_radius_km = 6371

    straight_distance_km = (
        2 * earth_radius_km * math.asin(math.sqrt(a))
    )

    # Approximate road distance from straight-line distance.
    road_distance_km = straight_distance_km * ROAD_DISTANCE_FACTOR

    travel_minutes = math.ceil(
        (road_distance_km / AVERAGE_DELIVERY_SPEED_KMPH) * 60
    )

    return int(prep_minutes) + travel_minutes

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

def get_user_cart(db: Session, user: User):
    cart = db.query(Cart).filter(
        Cart.user_id == user.id
    ).first()

    if not cart:
        cart = Cart(user_id=user.id)
        db.add(cart)
        db.commit()
        db.refresh(cart)

    return cart

def generate_cart_fingerprint(cart_items):
    cart_data = sorted(
        [
            {
                "dish_id": item.dish_id,
                "quantity": item.quantity
            }
            for item in cart_items
        ],
        key=lambda item: item["dish_id"]
    )

    fingerprint_data = json.dumps(
        cart_data,
        sort_keys=True
    )

    return hashlib.sha256(
        fingerprint_data.encode("utf-8")
    ).hexdigest()

def validate_dish_for_user(dish: Dish, user: User):
    # Normalize the user's dietary preference.
    preference = (
        (user.dietary_preference or "")
        .strip()
        .lower()
        .replace("-", "")
        .replace("_", "")
        .replace(" ", "")
    )

    dish_type = (
        (dish.veg_type or "")
        .strip()
        .lower()
        .replace("-", "")
        .replace("_", "")
        .replace(" ", "")
    )

    # Vegetarian users cannot order non-vegetarian or egg dishes.
    if preference in {"veg", "vegetarian"} and dish_type != "veg":
        raise HTTPException(
            400,
            f"{dish.name} does not match your vegetarian preference."
        )

    # Jain users must select vegetarian, Jain-friendly dishes.
    if preference == "jain":
        if dish_type != "veg" or not dish.jain_friendly:
            raise HTTPException(
                400,
                f"{dish.name} is not suitable for your Jain preference."
            )

    # Check the user's restricted allergens.
    user_allergens = {
        str(allergen).strip().lower()
        for allergen in (user.allergens or [])
        if str(allergen).strip()
    }

    dish_allergens = {
        str(allergen).strip().lower()
        for allergen in (dish.allergens or [])
        if str(allergen).strip()
    }

    conflicts = user_allergens.intersection(dish_allergens)

    if conflicts:
        raise HTTPException(
            400,
            f"{dish.name} contains your restricted allergen(s): "
            f"{', '.join(sorted(conflicts))}."
        )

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
    max_price: Optional[int] = None,
    min_rating: Optional[float] = None,
    max_delivery_eta: Optional[int] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    query = db.query(Restaurant).filter(Restaurant.is_open == True)

    if city:
        query = query.filter(Restaurant.city.ilike(f"%{city}%"))

    if cuisine:
        query = query.filter(Restaurant.cuisine.ilike(f"%{cuisine}%"))

    if max_price is not None:
        query = query.filter(
        Restaurant.dishes.any(Dish.price <= max_price)
    )

    if min_rating is not None:
        query = query.filter(Restaurant.rating >= min_rating)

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
    restaurant_results = []

    # A delivery ETA filter requires the customer's coordinates.
    if max_delivery_eta is not None:
        if (
            current_user.delivery_lat is None
            or current_user.delivery_lng is None
            ):
            raise HTTPException(
            400,
            "Save your delivery location to filter by delivery ETA."
            )

        if max_delivery_eta <= 0:
            raise HTTPException(
            400,
            "Maximum delivery ETA must be greater than zero."
        )

    for restaurant in restaurants:
        eligible_etas = []

        for dish in restaurant.dishes:
            if max_price is not None and dish.price > max_price:
                continue

            # Respect explicit dietary search filters.
            if (veg_only or exclusive_veg) and dish.veg_type != "veg":
                continue

            if nonveg_available and dish.veg_type != "nonveg":
                continue

            # Respect the customer's saved dietary preference and allergies.
            try:
                validate_dish_for_user(dish, current_user)

            except HTTPException:
                continue

            eta = calculate_delivery_eta(
                dish.prep_minutes,
                restaurant.lat,
                restaurant.lng,
                current_user.delivery_lat,
                current_user.delivery_lng
            )

            if eta is not None:
                eligible_etas.append(eta)

        # Fastest eligible dish at this restaurant.
        estimated_eta = min(eligible_etas) if eligible_etas else None

        # Apply maximum delivery ETA filter.
        if max_delivery_eta is not None:
            if estimated_eta is None or estimated_eta > max_delivery_eta:
                continue

        restaurant_results.append({
            "id": restaurant.id,
            "name": restaurant.name,
            "city": restaurant.city,
            "cuisine": restaurant.cuisine,
            "rating": restaurant.rating,
            "price_band": restaurant.price_band,
            "estimated_delivery_eta_minutes": estimated_eta
        })

    return {
    "count": len(restaurant_results),
    "restaurants": restaurant_results
    }



@router.get("/restaurants/{restaurant_id}/menu")
def get_menu(
    restaurant_id: str,
    veg_type: Optional[str] = None,
    jain_only: bool = False,
    exclude_allergens: Optional[str] = None,
    max_price: Optional[int] = None,
    max_prep_minutes: Optional[int] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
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

    if veg_type:
        query = query.filter(
            Dish.veg_type == veg_type.lower()
        )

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

    # Apply allergen, price and preparation-time filters
    filtered_dishes = []

    for dish in dishes:
        dish_allergens = {
            str(allergen).strip().lower()
            for allergen in (dish.allergens or [])
        }

        if excluded.intersection(dish_allergens):
            continue

        if max_price is not None and dish.price > max_price:
            continue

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
                "rating": d.rating,
                "delivery_eta_minutes": calculate_delivery_eta(
                    d.prep_minutes,
                    restaurant.lat,
                    restaurant.lng,
                    current_user.delivery_lat,
                    current_user.delivery_lng
                )
            }
            for d in filtered_dishes
        ]
    }

@router.post("/cart/items")
def add_to_cart(
    item: CartItemRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
    ):
    if item.quantity < 1 or item.quantity > 20:
        raise HTTPException(
            400,
            "Quantity must be between 1 and 20"
        )

    dish = db.query(Dish).filter(
        Dish.id == item.dish_id
    ).first()

    if not dish:
        raise HTTPException(404, "Dish not found")

    validate_dish_for_user(dish, current_user)

    restaurant = db.query(Restaurant).filter(
        Restaurant.id == dish.restaurant_id
    ).first()

    if not restaurant or not restaurant.is_open:
        raise HTTPException(
            400,
            "Restaurant is currently closed"
        )

    cart = get_user_cart(db, current_user)

    cart_item = db.query(CartItem).filter(
        CartItem.cart_id == cart.id,
        CartItem.dish_id == dish.id
    ).first()

    current_quantity = cart_item.quantity if cart_item else 0
    new_quantity = current_quantity + item.quantity

    if new_quantity > 20:
        raise HTTPException(
            400,
            "Maximum quantity per dish is 20"
        )

    if cart_item:
        cart_item.quantity = new_quantity
    else:
        cart_item = CartItem(
            cart_id=cart.id,
            dish_id=dish.id,
            quantity=item.quantity
        )
        db.add(cart_item)

    db.commit()

    cart_items = db.query(CartItem).filter(
        CartItem.cart_id == cart.id
    ).all()

    grand_total = 0

    for entry in cart_items:
        cart_dish = db.query(Dish).filter(
            Dish.id == entry.dish_id
        ).first()

        if cart_dish:
            grand_total += cart_dish.price * entry.quantity

    return {
        "message": "Item added to cart",
        "dish_id": dish.id,
        "dish_name": dish.name,
        "quantity": new_quantity,
        "grand_total": grand_total,
        "requires_additional_confirmation": grand_total > 2000
    }

@router.get("/cart")
def view_cart(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    cart = get_user_cart(db, current_user)

    cart_items = db.query(CartItem).filter(
        CartItem.cart_id == cart.id
    ).all()

    items = []
    grand_total = 0

    for entry in cart_items:
        dish = db.query(Dish).filter(
            Dish.id == entry.dish_id
        ).first()

        if dish:
            item_total = dish.price * entry.quantity
            grand_total += item_total

            items.append({
                "dish_id": dish.id,
                "dish_name": dish.name,
                "quantity": entry.quantity,
                "unit_price": dish.price,
                "total_price": item_total
            })

    return {
        "items": items,
        "grand_total": grand_total
    }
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
    request: PreviewOrderRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    cart = get_user_cart(db, current_user)

    cart_items = db.query(CartItem).filter(
        CartItem.cart_id == cart.id
    ).all()

    if not cart_items:
        raise HTTPException(400, "Your cart is empty")

    items = []
    total = 0

    for entry in cart_items:
        dish = db.query(Dish).filter(
            Dish.id == entry.dish_id
        ).first()

        if not dish:
            raise HTTPException(
                404,
                f"Dish {entry.dish_id} not found"
            )

        validate_dish_for_user(dish, current_user)

        restaurant = db.query(Restaurant).filter(
            Restaurant.id == dish.restaurant_id
        ).first()

        if not restaurant or not restaurant.is_open:
            raise HTTPException(
                400,
                f"{dish.name}'s restaurant is currently closed"
            )

        item_total = dish.price * entry.quantity
        total += item_total

        items.append({
            "dish_id": dish.id,
            "dish_name": dish.name,
            "quantity": entry.quantity,
            "unit_price": dish.price,
            "total_price": item_total
        })

    # Update only the authenticated customer's own profile.
    if request.customer_name is not None:
        current_user.customer_name = request.customer_name.strip()

    if request.delivery_address is not None:
        current_user.delivery_address = request.delivery_address.strip()

    if request.city is not None:
        current_user.city = request.city.strip()

    # Require a complete delivery destination.
    if not current_user.delivery_address or not current_user.city:
        raise HTTPException(
        400,
        "Please provide your delivery address and city before checkout."
    )

    requires_confirmation = total > 2000

    confirmation = OrderConfirmation(
    confirmation_id=str(uuid.uuid4()),
    user_id=current_user.id,
    cart_fingerprint=generate_cart_fingerprint(cart_items),
    total=total,
    expires_at=datetime.utcnow() + timedelta(minutes=10)
    )

    db.add(confirmation)
    db.commit()
    db.refresh(confirmation)

    return {
        "customer_name": current_user.customer_name,
        "delivery_address": current_user.delivery_address,
        "city": current_user.city,
        "items": items,
        "total": total,
        "confirmation_id": confirmation.confirmation_id,
        "status": "preview_only",
        "requires_additional_confirmation": requires_confirmation,
        "message": (
            "This order exceeds ₹2,000. Please explicitly confirm before placing it."
            if requires_confirmation
            else "Review the order and confirm before placing it."
        )
    }

@router.post("/orders")
def place_order(
    request: OrderRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    if not request.customer_approved:
        raise HTTPException(
            400,
            "Explicit customer approval is required before placing an order."
        )
    cart = get_user_cart(db, current_user)

    cart_items = db.query(CartItem).filter(
        CartItem.cart_id == cart.id
    ).all()

    if not cart_items:
        raise HTTPException(400, "Your cart is empty")

    # Find the confirmation generated during checkout preview.
    confirmation = db.query(OrderConfirmation).filter(
        OrderConfirmation.confirmation_id == request.confirmation_id,
        OrderConfirmation.user_id == current_user.id
    ).first()

    if not confirmation:
        raise HTTPException(
            400,
            "Invalid confirmation ID. Please preview your order again."
        )

    if confirmation.used:
        raise HTTPException(
            400,
            "This confirmation ID has already been used."
        )

    if confirmation.expires_at <= datetime.utcnow():
        raise HTTPException(
            400,
            "Your confirmation has expired. Please preview your order again."
        )

    # Validate every item and calculate the current total.
    items = []
    total = 0

    for entry in cart_items:
        dish = db.query(Dish).filter(
            Dish.id == entry.dish_id
        ).first()

        if not dish:
            raise HTTPException(404, f"Dish {entry.dish_id} not found")

        validate_dish_for_user(dish, current_user)

        restaurant = db.query(Restaurant).filter(
            Restaurant.id == dish.restaurant_id
        ).first()

        if not restaurant or not restaurant.is_open:
            raise HTTPException(
                400,
                f"{dish.name}'s restaurant is currently closed"
            )

        item_total = dish.price * entry.quantity
        total += item_total

        items.append({
            "dish_id": dish.id,
            "dish_name": dish.name,
            "quantity": entry.quantity,
            "unit_price": dish.price,
            "total_price": item_total
        })

    # Ensure the cart and total still match the preview.
    current_fingerprint = generate_cart_fingerprint(cart_items)

    if (
        confirmation.cart_fingerprint != current_fingerprint
        or confirmation.total != total
    ):
        raise HTTPException(
            400,
            "Your cart has changed since preview. Please preview again."
        )

    # Require explicit additional approval above ₹2,000.
    if total > 2000 and not request.additional_confirmation:
        raise HTTPException(
            400,
            "Order exceeds ₹2,000. Additional confirmation is required."
        )

    order_id = "ORD-" + uuid.uuid4().hex[:8].upper()

    new_order = CustomerOrder(
        order_id=order_id,
        user_id=current_user.id,
        customer_name=current_user.customer_name,
        delivery_address=current_user.delivery_address,
        city=current_user.city,
        total=total,
        status="PLACED"
    )

    new_order.status_history.append(
        OrderStatusHistory(status="PLACED")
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
        # Consume the confirmation so it cannot be reused.
        confirmation.used = True

        db.add(new_order)

        # Clear only this user's cart.
        for entry in cart_items:
            db.delete(entry)

        db.commit()
        db.refresh(new_order)

        return serialize_order(new_order)

    except Exception:
        db.rollback()
        raise HTTPException(
            500,
            "Could not save the order. Please try again."
        )

@router.get("/orders")
def order_history(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    orders = (
        db.query(CustomerOrder)
        .options(joinedload(CustomerOrder.items))
        .filter(CustomerOrder.user_id == current_user.id)
        .order_by(CustomerOrder.created_at.desc())
        .all()
    )

    return {
        "count": len(orders),
        "orders": [
            serialize_order(order)
            for order in orders
        ]
    }

@router.get("/orders/{order_id}")
def track_order(
    order_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    order = (
        db.query(CustomerOrder)
        .options(joinedload(CustomerOrder.items))
        .filter(
            CustomerOrder.order_id == order_id,
            CustomerOrder.user_id == current_user.id
        )
        .first()
    )

    if not order:
        raise HTTPException(404, "Order not found")

    return serialize_order(order)

@router.post("/orders/{order_id}/advance")
def advance_order_status(
    order_id: str,
    db: Session = Depends(get_db),
    simulator_key: str = Header(
        default="",
        alias="X-Simulator-Key"
    )
):
    expected_key = os.getenv("SIMULATOR_API_KEY")

    if not expected_key:
        raise HTTPException(
        503,
        "Order simulator is not configured."
    )

    if not hmac.compare_digest(simulator_key, expected_key):
        raise HTTPException(
        401,
        "Invalid simulator credentials."
    )
    order = db.query(CustomerOrder).filter(
    CustomerOrder.order_id == order_id
).first()

    if not order:
        raise HTTPException(404, "Order not found")

    status_flow = [
    "PLACED",
    "ACCEPTED",
    "PREPARING",
    "OUT_FOR_DELIVERY",
    "DELIVERED"
]

    if order.status == "CANCELLED":
        raise HTTPException(
            400,
            "Cancelled orders cannot be advanced"
        )

    if order.status == "DELIVERED":
        raise HTTPException(
            400,
            "Order has already been delivered"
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
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    order = db.query(CustomerOrder).filter(
        CustomerOrder.order_id == order_id,
        CustomerOrder.user_id == current_user.id
    ).first()

    if not order:
        raise HTTPException(404, "Order not found")

    if order.status == "CANCELLED":
        raise HTTPException(400, "Order is already cancelled")

    if order.status != "PLACED":
        raise HTTPException(400, "This order cannot be cancelled")

    order.status = "CANCELLED"
    order.cancellation_reason = request.reason

    order.status_history.append(
        OrderStatusHistory(status="CANCELLED")
    )

    db.commit()
    db.refresh(order)

    return {
        "message": "Order cancelled successfully",
        "order": serialize_order(order)
    }
