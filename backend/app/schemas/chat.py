
from typing import Optional
from pydantic import BaseModel, Field


class CustomerProfile(BaseModel):
    customer_name: Optional[str] = None
    city: Optional[str] = None
    delivery_address: Optional[str] = None


class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=2000)
    profile: Optional[CustomerProfile] = None


class ChatResponse(BaseModel):
    reply: str
