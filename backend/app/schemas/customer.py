from pydantic import BaseModel, EmailStr
from typing import Optional, List, Any
from datetime import datetime


class CustomerIdentityOut(BaseModel):
    id: int
    identity_type: str
    identity_value: str
    source: Optional[str]
    confidence_score: float
    is_primary: bool

    class Config:
        from_attributes = True


class CustomerProfileOut(BaseModel):
    id: int
    customer_id: int
    recency_days: Optional[int]
    frequency: Optional[int]
    monetary_value: Optional[float]
    rfm_score: Optional[float]
    rfm_segment: Optional[str]
    total_revenue: float
    average_order_value: float
    lifetime_value: float
    predicted_ltv: float
    purchase_frequency: float
    engagement_score: float
    email_open_rate: float
    email_click_rate: float
    website_sessions: int
    churn_score: float
    churn_risk: Optional[str]
    sentiment_score: float
    sentiment_label: Optional[str]
    preferred_category: Optional[str]
    preferred_channel: Optional[str]
    top_products: Optional[Any]
    loyalty_tier: Optional[str]
    loyalty_points: int
    first_purchase_date: Optional[datetime]
    last_purchase_date: Optional[datetime]
    last_activity_date: Optional[datetime]
    is_golden: bool
    processed_at: Optional[datetime]

    class Config:
        from_attributes = True


class CustomerOut(BaseModel):
    id: int
    external_id: str
    first_name: str
    last_name: str
    email: str
    phone: Optional[str]
    gender: Optional[str]
    age: Optional[int]
    city: Optional[str]
    state: Optional[str]
    country: Optional[str]
    company: Optional[str]
    job_title: Optional[str]
    industry: Optional[str]
    annual_income: Optional[float]
    source: Optional[str]
    is_active: bool
    is_duplicate: bool
    created_at: datetime

    class Config:
        from_attributes = True


class CustomerListOut(BaseModel):
    total: int
    page: int
    page_size: int
    items: List[CustomerOut]


class CustomerDetailOut(BaseModel):
    customer: CustomerOut
    profile: Optional[CustomerProfileOut]
    identities: List[CustomerIdentityOut]
    recent_transactions: List[Any]
    recent_events: List[Any]
    recent_reviews: List[Any]
    email_engagements: List[Any]
    predictions: List[Any]
    recommendations: List[Any]

    class Config:
        from_attributes = True
