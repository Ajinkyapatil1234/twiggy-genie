
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, EmailStr, Field


DietType = Literal["veg", "jain", "eggetarian", "nonveg"]


class UserRegister(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8, max_length=72)
    full_name: str = Field(min_length=1, max_length=150)
    address: str = Field(min_length=1, max_length=500)
    city: str = Field(min_length=1, max_length=100)
    diet: DietType
    allergens: list[str] = Field(default_factory=list)
    default_budget: Decimal = Field(
        default=Decimal("500"),
        gt=0,
        max_digits=10,
        decimal_places=2
    )


class UserLogin(BaseModel):
    email: EmailStr
    password: str


class TokenResponse(BaseModel):
    token: str
    token_type: str = "bearer"


class EvalTokenRequest(BaseModel):
    diet: DietType
    allergens: list[str] = Field(default_factory=list)
    city: str = Field(min_length=1, max_length=100)
    budget: Decimal = Field(
        default=Decimal("500"),
        gt=0,
        max_digits=10,
        decimal_places=2
    )
