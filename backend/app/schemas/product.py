from pydantic import BaseModel
from typing import Optional, List, Any
from datetime import datetime


class ProductOut(BaseModel):
    id: int
    sku: str
    name: str
    description: Optional[str]
    category: str
    sub_category: Optional[str]
    brand: Optional[str]
    price: float
    stock_quantity: int
    image_url: Optional[str]
    rating: float
    review_count: int
    is_active: bool
    created_at: datetime

    class Config:
        from_attributes = True


class ProductListOut(BaseModel):
    total: int
    page: int
    page_size: int
    items: List[ProductOut]
