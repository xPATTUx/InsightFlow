from sqlalchemy import Column, Integer, String, Float, DateTime, ForeignKey, JSON, Boolean, Text
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.db.base import Base


class WebsiteEvent(Base):
    __tablename__ = "website_events"

    id = Column(Integer, primary_key=True, index=True)
    event_id = Column(String(100), unique=True, index=True)
    customer_id = Column(Integer, ForeignKey("customers.id"), nullable=True)
    session_id = Column(String(100), index=True)
    event_type = Column(String(50), index=True)  # page_view, product_view, add_to_cart, purchase, search
    page_url = Column(String(500))
    page_title = Column(String(255))
    product_id = Column(Integer, ForeignKey("products.id"), nullable=True)
    category = Column(String(100))
    search_query = Column(String(255))
    referrer = Column(String(500))
    device_type = Column(String(50))  # desktop, mobile, tablet
    browser = Column(String(50))
    os = Column(String(50))
    ip_address = Column(String(50))
    country = Column(String(100))
    city = Column(String(100))
    session_duration = Column(Float)  # seconds
    page_depth = Column(Integer)
    is_bounce = Column(Boolean, default=False)
    utm_source = Column(String(100))
    utm_medium = Column(String(100))
    utm_campaign = Column(String(100))
    properties = Column(JSON)
    event_timestamp = Column(DateTime, nullable=False)
    created_at = Column(DateTime, server_default=func.now())

    customer = relationship("Customer", back_populates="website_events")
