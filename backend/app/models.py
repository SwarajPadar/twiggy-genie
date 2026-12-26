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
from datetime import datetime
from app.database import Base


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

    customer_name = Column(String, nullable=False)
    delivery_address = Column(Text, nullable=False)
    city = Column(String, nullable=False)

    total = Column(Integer, nullable=False)
    status = Column(String, default="confirmed", nullable=False)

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
