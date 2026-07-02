from datetime import datetime
from decimal import Decimal
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator


class ProductBaseSchema(BaseModel):
    name: str = Field(min_length=1, max_length=255)
    slug: str = Field(min_length=1, max_length=280)
    description: Optional[str] = None
    sku: str = Field(min_length=1, max_length=100)
    price: Decimal = Field(gt=0)
    discount_price: Optional[Decimal] = Field(default=None, ge=0)
    stock: int = Field(default=0, ge=0)
    is_available: bool = True
    is_featured: bool = False
    category_id: int
    brand_id: Optional[int] = None

    @field_validator("slug", "sku")
    @classmethod
    def strip_identifier(cls, value: str):
        return value.strip()


class ProductCreateSchema(ProductBaseSchema):
    pass


class ProductUpdateSchema(BaseModel):
    name: Optional[str] = Field(default=None, min_length=1, max_length=255)
    slug: Optional[str] = Field(default=None, min_length=1, max_length=280)
    description: Optional[str] = None
    sku: Optional[str] = Field(default=None, min_length=1, max_length=100)
    price: Optional[Decimal] = Field(default=None, gt=0)
    discount_price: Optional[Decimal] = Field(default=None, ge=0)
    stock: Optional[int] = Field(default=None, ge=0)
    is_available: Optional[bool] = None
    is_featured: Optional[bool] = None
    category_id: Optional[int] = None
    brand_id: Optional[int] = None

    @field_validator("slug", "sku")
    @classmethod
    def strip_optional_identifier(cls, value: Optional[str]):
        if value is None:
            return value
        return value.strip()


class ProductOutSchema(BaseModel):
    id: int
    name: str
    slug: str
    description: Optional[str]
    sku: str
    price: Decimal
    discount_price: Optional[Decimal]
    stock: int
    is_available: bool
    is_featured: bool
    category_id: int
    brand_id: Optional[int]
    created_at: datetime
    updated_at: Optional[datetime]

    model_config = ConfigDict(from_attributes=True)
