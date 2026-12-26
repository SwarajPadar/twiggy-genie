
from pydantic import BaseModel, Field
from typing import Optional


class CartItemRequest(BaseModel):
    dish_id: str
    quantity: int = Field(default=1, ge=1, le=20)


class CartItemResponse(BaseModel):
    dish_id: str
    dish_name: str
    quantity: int
    unit_price: int
    total_price: int


class OrderRequest(BaseModel):
    customer_name: str
    delivery_address: str
    city: str
    confirmed: bool = False


class CancelOrderRequest(BaseModel):
    reason: Optional[str] = "Customer requested cancellation"
