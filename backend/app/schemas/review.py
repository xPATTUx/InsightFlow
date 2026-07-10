from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime


class CustomerReviewOut(BaseModel):
    id: int
    customer_id: int
    product_id: int
    rating: int
    title: Optional[str]
    review_text: Optional[str]
    sentiment_score: Optional[float]
    sentiment_label: Optional[str]
    is_verified: bool
    review_date: datetime
    customer_name: Optional[str] = None
    product_name: Optional[str] = None

    class Config:
        from_attributes = True


class CustomerReviewListOut(BaseModel):
    total: int
    page: int
    page_size: int
    items: List[CustomerReviewOut]
