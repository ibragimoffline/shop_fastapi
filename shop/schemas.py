from datetime import datetime
from typing import Optional
from pydantic import BaseModel


class CommentCreate(BaseModel):
    text: str
    rating: Optional[int] = None
    user_id: int
    product_id: int
    parent_id: Optional[int] = None


class CommentUpdate(BaseModel):
    text: str
    rating: Optional[int] = None


class CommentResponse(BaseModel):
    id: int
    text: str
    rating: Optional[int]
    is_active: bool
    user_id: int
    product_id: int
    parent_id: Optional[int]
    created_at: datetime
    updated_at: Optional[datetime]

    model_config = {"from_attributes": True}


class SavedProductCreate(BaseModel):
    user_id: int
    product_id: int


class SavedProductResponse(BaseModel):
    id: int
    user_id: int
    product_id: int
    created_at: datetime

    model_config = {"from_attributes": True}

