from sqlalchemy import Column, Integer, String, Float, DateTime, Boolean, Text, JSON, ForeignKey, Enum
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
import enum
from app.db.base import Base


class GenderEnum(str, enum.Enum):
    male = "male"
    female = "female"
    other = "other"


class Customer(Base):
    __tablename__ = "customers"

    id = Column(Integer, primary_key=True, index=True)
    external_id = Column(String(100), unique=True, index=True)
    first_name = Column(String(100), nullable=False)
    last_name = Column(String(100), nullable=False)
    email = Column(String(255), unique=True, index=True, nullable=False)
    phone = Column(String(50))
    date_of_birth = Column(DateTime)
    gender = Column(String(20))
    age = Column(Integer)
    address_line1 = Column(String(255))
    address_line2 = Column(String(255))
    city = Column(String(100))
    state = Column(String(100))
    country = Column(String(100))
    zip_code = Column(String(20))
    company = Column(String(255))
    job_title = Column(String(255))
    industry = Column(String(100))
    annual_income = Column(Float)
    source = Column(String(100))  # web, mobile, crm, pos, etc.
    is_active = Column(Boolean, default=True)
    is_duplicate = Column(Boolean, default=False)
    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now())

    # Relationships
    identities = relationship("CustomerIdentity", back_populates="customer")
    profile = relationship("CustomerProfile", back_populates="customer", uselist=False)
    transactions = relationship("Transaction", back_populates="customer")
    website_events = relationship("WebsiteEvent", back_populates="customer")
    reviews = relationship("CustomerReview", back_populates="customer")
    email_engagements = relationship("EmailEngagement", back_populates="customer")
    predictions = relationship("MLPrediction", back_populates="customer")
    recommendations = relationship("Recommendation", back_populates="customer")
    segment_memberships = relationship("SegmentCustomer", back_populates="customer")


class CustomerIdentity(Base):
    __tablename__ = "customer_identities"

    id = Column(Integer, primary_key=True, index=True)
    customer_id = Column(Integer, ForeignKey("customers.id"), nullable=False)
    identity_type = Column(String(50))  # email, phone, cookie_id, device_id, crm_id
    identity_value = Column(String(255), index=True)
    source = Column(String(100))
    confidence_score = Column(Float, default=1.0)
    is_primary = Column(Boolean, default=False)
    resolved_at = Column(DateTime)
    created_at = Column(DateTime, server_default=func.now())

    customer = relationship("Customer", back_populates="identities")


class CustomerProfile(Base):
    __tablename__ = "customer_profiles"

    id = Column(Integer, primary_key=True, index=True)
    customer_id = Column(Integer, ForeignKey("customers.id"), unique=True, nullable=False)

    # RFM Scores
    recency_days = Column(Integer)
    frequency = Column(Integer)
    monetary_value = Column(Float)
    rfm_score = Column(Float)
    rfm_segment = Column(String(50))  # Champions, Loyal, At Risk, etc.

    # Financial Metrics
    total_revenue = Column(Float, default=0.0)
    average_order_value = Column(Float, default=0.0)
    lifetime_value = Column(Float, default=0.0)
    predicted_ltv = Column(Float, default=0.0)
    purchase_frequency = Column(Float, default=0.0)

    # Engagement
    engagement_score = Column(Float, default=0.0)
    email_open_rate = Column(Float, default=0.0)
    email_click_rate = Column(Float, default=0.0)
    website_sessions = Column(Integer, default=0)
    pages_per_session = Column(Float, default=0.0)
    avg_session_duration = Column(Float, default=0.0)

    # Predictions
    churn_score = Column(Float, default=0.0)
    churn_risk = Column(String(20))  # low, medium, high
    sentiment_score = Column(Float, default=0.0)
    sentiment_label = Column(String(20))  # positive, neutral, negative

    # Preferences
    preferred_category = Column(String(100))
    preferred_channel = Column(String(50))
    top_products = Column(JSON)  # list of product ids
    browsed_categories = Column(JSON)

    # Loyalty
    loyalty_tier = Column(String(50))  # Bronze, Silver, Gold, Platinum
    loyalty_points = Column(Integer, default=0)

    # Dates
    first_purchase_date = Column(DateTime)
    last_purchase_date = Column(DateTime)
    last_activity_date = Column(DateTime)

    # Processing
    profile_completeness = Column(Float, default=0.0)
    is_golden = Column(Boolean, default=False)
    processed_at = Column(DateTime)
    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now())

    customer = relationship("Customer", back_populates="profile")
