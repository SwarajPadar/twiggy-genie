
from pydantic import BaseModel, EmailStr, Field
from typing import Optional, List


class UserRegister(BaseModel):
    customer_name: str = Field(min_length=2, max_length=100)
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)

    city: Optional[str] = None
    delivery_address: Optional[str] = None

    delivery_lat: Optional[float] = Field(
    default=None,
    ge=-90,
    le=90
    )

    delivery_lng: Optional[float] = Field(
    default=None,
    ge=-180,
    le=180
    )
    dietary_preference: Optional[str] = None
    allergens: List[str] = Field(default_factory=list)

    default_budget: int = Field(default=2000, ge=1)


class UserLogin(BaseModel):
    email: EmailStr
    password: str


class UserResponse(BaseModel):
    id: str
    customer_name: str
    email: EmailStr
    city: Optional[str] = None
    delivery_address: Optional[str] = None
    delivery_lat: Optional[float] = None
    delivery_lng: Optional[float] = None
    dietary_preference: Optional[str] = None
    allergens: List[str]
    default_budget: int
    is_active: bool


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserResponse
