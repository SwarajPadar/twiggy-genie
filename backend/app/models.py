
import uuid
from sqlalchemy import (
    Column,
    String,
    Integer,
    Float,
    Boolean,
    Text,
    ForeignKey,
    DateTime
)
from sqlalchemy.types import JSON
from sqlalchemy.orm import relationship
from datetime import datetime, timedelta
from app.database import Base

class User(Base):
    __tablename__ = "users"

    id = Column(
        String,
        primary_key=True,
        default=lambda: str(uuid.uuid4())
    )

    email = Column(
        String,
        unique=True,
        index=True,
        nullable=False
    )

    password_hash = Column(String, nullable=False)

    customer_name = Column(String, nullable=False)

    delivery_address = Column(Text, nullable=True)

    delivery_lat = Column(Float, nullable=True)
    delivery_lng = Column(Float, nullable=True)

    city = Column(String, nullable=True)

    dietary_preference = Column(
        String,
        nullable=True,
        default=None
    )

    allergens = Column(
        JSON,
        default=list,
        nullable=False
    )

    default_budget = Column(
        Integer,
        default=2000,
        nullable=False
    )

    is_active = Column(
        Boolean,
        default=True,
        nullable=False
    )

    created_at = Column(
        DateTime,
        default=datetime.utcnow,
        nullable=False
    )

    orders = relationship(
    "CustomerOrder",
    back_populates="user"
    )

class Restaurant(Base):
    __tablename__ = "restaurants"

    id = Column(String, primary_key=True, index=True)

    name = Column(String, nullable=False)
    city = Column(String, nullable=False, index=True)
    cuisine = Column(String, nullable=False, index=True)
    description = Column(Text)

    lat = Column(Float)
    lng = Column(Float)

    rating = Column(Float)
    open_hours = Column(String)
    is_open = Column(Boolean, default=True)

    price_band = Column(Integer)

    dishes = relationship(
        "Dish",
        back_populates="restaurant"
    )


class Dish(Base):
    __tablename__ = "dishes"

    id = Column(String, primary_key=True, index=True)

    restaurant_id = Column(
        String,
        ForeignKey("restaurants.id"),
        nullable=False,
        index=True
    )

    name = Column(String, nullable=False)
    veg_type = Column(String, nullable=False)

    jain_friendly = Column(Boolean, default=False)
    spice_level = Column(Integer)

    allergens = Column(JSON, default=list)

    price = Column(Integer, nullable=False)
    prep_minutes = Column(Integer)

    rating = Column(Float)

    restaurant = relationship(
        "Restaurant",
        back_populates="dishes"
    )

class CustomerOrder(Base):
    __tablename__ = "orders"

    order_id = Column(String, primary_key=True, index=True)
    user_id = Column(
        String,
        ForeignKey("users.id"),
        nullable=True,
        index=True
    )

    user = relationship(
        "User",
        back_populates="orders"
    )
    customer_name = Column(String, nullable=False)
    delivery_address = Column(Text, nullable=False)
    city = Column(String, nullable=False)

    total = Column(Integer, nullable=False)
    status = Column(String, default="PLACED", nullable=False)

    cancellation_reason = Column(Text, nullable=True)
    created_at = Column(
        DateTime,
        default=datetime.utcnow,
        nullable=False
    )

    items = relationship(
        "OrderItem",
        back_populates="order",
        cascade="all, delete-orphan"
    )
    status_history = relationship(
    "OrderStatusHistory",
    back_populates="order",
    cascade="all, delete-orphan",
    order_by="OrderStatusHistory.changed_at"
    )


class OrderItem(Base):
    __tablename__ = "order_items"

    id = Column(Integer, primary_key=True, autoincrement=True)

    order_id = Column(
        String,
        ForeignKey("orders.order_id"),
        nullable=False,
        index=True
    )

    dish_id = Column(String, nullable=False)
    dish_name = Column(String, nullable=False)

    quantity = Column(Integer, nullable=False)
    unit_price = Column(Integer, nullable=False)
    total_price = Column(Integer, nullable=False)

    order = relationship(
        "CustomerOrder",
        back_populates="items"
    )


class OrderStatusHistory(Base):
    __tablename__ = "order_status_history"

    id = Column(Integer, primary_key=True, autoincrement=True)

    order_id = Column(
        String,
        ForeignKey("orders.order_id"),
        nullable=False,
        index=True
    )

    status = Column(String, nullable=False)

    changed_at = Column(
        DateTime,
        default=datetime.utcnow,
        nullable=False
    )

    order = relationship(
    "CustomerOrder",
    back_populates="status_history"
)


class Cart(Base):
    __tablename__ = "carts"

    id = Column(
        String,
        primary_key=True,
        default=lambda: str(uuid.uuid4())
    )

    user_id = Column(
        String,
        ForeignKey("users.id"),
        unique=True,
        nullable=False,
        index=True
    )

    created_at = Column(
        DateTime,
        default=datetime.utcnow,
        nullable=False
    )

    items = relationship(
        "CartItem",
        back_populates="cart",
        cascade="all, delete-orphan"
    )


class CartItem(Base):
    __tablename__ = "cart_items"

    id = Column(
        Integer,
        primary_key=True,
        autoincrement=True
    )

    cart_id = Column(
        String,
        ForeignKey("carts.id"),
        nullable=False,
        index=True
    )

    dish_id = Column(
        String,
        ForeignKey("dishes.id"),
        nullable=False
    )

    quantity = Column(
        Integer,
        nullable=False,
        default=1
    )

    cart = relationship(
        "Cart",
        back_populates="items"
    )

class OrderConfirmation(Base):
    __tablename__ = "order_confirmations"

    confirmation_id = Column(
        String,
        primary_key=True,
        default=lambda: str(uuid.uuid4())
    )

    user_id = Column(
        String,
        ForeignKey("users.id"),
        nullable=False,
        index=True
    )

    cart_fingerprint = Column(
        String,
        nullable=False
    )

    total = Column(
        Integer,
        nullable=False
    )

    expires_at = Column(
        DateTime,
        nullable=False
    )

    used = Column(
        Boolean,
        default=False,
        nullable=False
    )

    created_at = Column(
        DateTime,
        default=datetime.utcnow,
        nullable=False
    )