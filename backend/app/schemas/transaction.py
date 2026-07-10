from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime


class TransactionOut(BaseModel):
    id: int
    transaction_id: str
    customer_id: int
    product_id: int
    quantity: int
    unit_price: float
    total_amount: float
    discount_amount: float
    currency: str
    payment_method: Optional[str]
    channel: Optional[str]
    status: str
    transaction_date: datetime
    # Joined fields
    customer_name: Optional[str] = None
    product_name: Optional[str] = None
    category: Optional[str] = None

    class Config:
        from_attributes = True


class TransactionListOut(BaseModel):
    total: int
    page: int
    page_size: int
    items: List[TransactionOut]
