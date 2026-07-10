from pydantic import BaseModel
from typing import Optional, List, Any
from datetime import datetime


class EmailTemplateOut(BaseModel):
    id: int
    name: str
    template_type: str
    subject_template: str
    is_active: bool
    created_at: datetime

    class Config:
        from_attributes = True


class EmailLogOut(BaseModel):
    id: int
    customer_id: int
    recipient_email: str
    subject: Optional[str]
    template_type: Optional[str]
    status: str
    recommended_products: Optional[Any]
    sent_at: Optional[datetime]
    created_at: datetime
    customer_name: Optional[str] = None

    class Config:
        from_attributes = True


class EmailAnalyticsOut(BaseModel):
    id: int
    date: datetime
    template_type: Optional[str]
    emails_sent: int
    emails_delivered: int
    emails_opened: int
    emails_clicked: int
    emails_converted: int
    emails_bounced: int
    revenue_attributed: float
    open_rate: float
    click_rate: float
    conversion_rate: float
    bounce_rate: float

    class Config:
        from_attributes = True


class EmailCampaignRequest(BaseModel):
    customer_ids: Optional[List[int]] = None
    segment_id: Optional[int] = None
    template_type: Optional[str] = None  # auto-select if None
    send_immediately: bool = False


class EmailSendResponse(BaseModel):
    total_generated: int
    total_sent: int
    total_failed: int
    email_log_ids: List[int]
    message: str
