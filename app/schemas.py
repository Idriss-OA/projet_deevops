"""Pydantic request and response schemas."""

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, StringConstraints
from typing import Annotated

NonEmptyString = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]


class ProductBase(BaseModel):
    name: NonEmptyString = Field(max_length=160)
    description: str = Field(default="", max_length=2000)
    category: NonEmptyString = Field(max_length=80)
    price: float = Field(gt=0, allow_inf_nan=False)
    quantity: int = Field(ge=0)


class ProductCreate(ProductBase):
    pass


class ProductUpdate(ProductBase):
    pass


class ProductRead(ProductBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    created_at: datetime


class ProductPage(BaseModel):
    items: list[ProductRead]
    total: int
    page: int
    page_size: int


class StockRead(BaseModel):
    product_id: int
    product_name: str
    quantity: int
    in_stock: bool
