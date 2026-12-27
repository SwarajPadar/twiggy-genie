from typing import Optional, Literal
from pydantic import BaseModel, Field


class CustomerProfile(BaseModel):
    customer_name: Optional[str] = None
    city: Optional[str] = None
    delivery_address: Optional[str] = None


class ChatMessage(BaseModel):
    role: Literal["user", "assistant"]
    text: str = Field(min_length=1, max_length=2000)


class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=2000)
    history: list[ChatMessage] = Field(default_factory=list, max_length=12)
    profile: Optional[CustomerProfile] = None


class ChatResponse(BaseModel):
    reply: str