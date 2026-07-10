from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime


class WebsiteEventOut(BaseModel):
    id: int
    event_id: str
    customer_id: Optional[int]
    session_id: str
    event_type: str
    page_url: Optional[str]
    page_title: Optional[str]
    product_id: Optional[int]
    category: Optional[str]
    device_type: Optional[str]
    country: Optional[str]
    city: Optional[str]
    event_timestamp: datetime

    class Config:
        from_attributes = True


class WebsiteEventListOut(BaseModel):
    total: int
    page: int
    page_size: int
    items: List[WebsiteEventOut]
