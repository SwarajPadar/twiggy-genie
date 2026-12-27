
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


class PreviewOrderRequest(BaseModel):
    customer_name: Optional[str] = Field(
        default=None,
        min_length=2,
        max_length=100
    )

    delivery_address: Optional[str] = Field(
        default=None,
        min_length=5,
        max_length=500
    )

    city: Optional[str] = Field(
        default=None,
        min_length=2,
        max_length=100
    )


class OrderRequest(BaseModel):
    confirmation_id: str = Field(min_length=1)
    customer_approved: bool = False
    additional_confirmation: bool = False


class CancelOrderRequest(BaseModel):
    reason: Optional[str] = "Customer requested cancellation"
