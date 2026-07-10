from sqlalchemy import Column, Integer, String, Float, DateTime, ForeignKey, Text, Boolean, JSON
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.db.base import Base


class EmailEngagement(Base):
    __tablename__ = "email_engagements"

    id = Column(Integer, primary_key=True, index=True)
    customer_id = Column(Integer, ForeignKey("customers.id"), nullable=False)
    email_log_id = Column(Integer, ForeignKey("email_logs.id"), nullable=True)
    campaign_id = Column(String(100))
    subject = Column(String(500))
    template_type = Column(String(100))
    sent_at = Column(DateTime)
    delivered_at = Column(DateTime)
    opened_at = Column(DateTime)
    clicked_at = Column(DateTime)
    converted_at = Column(DateTime)
    unsubscribed_at = Column(DateTime)
    bounced_at = Column(DateTime)
    is_delivered = Column(Boolean, default=False)
    is_opened = Column(Boolean, default=False)
    is_clicked = Column(Boolean, default=False)
    is_converted = Column(Boolean, default=False)
    is_unsubscribed = Column(Boolean, default=False)
    is_bounced = Column(Boolean, default=False)
    revenue_attributed = Column(Float, default=0.0)
    created_at = Column(DateTime, server_default=func.now())

    customer = relationship("Customer", back_populates="email_engagements")
    email_log = relationship("EmailLog", back_populates="engagements")


class EmailTemplate(Base):
    __tablename__ = "email_templates"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(255), nullable=False)
    template_type = Column(String(100))  # recommendation, retention, loyalty
    subject_template = Column(String(500))
    html_content = Column(Text)
    text_content = Column(Text)
    variables = Column(JSON)  # list of variable names used
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now())

    email_logs = relationship("EmailLog", back_populates="template")


class EmailLog(Base):
    __tablename__ = "email_logs"

    id = Column(Integer, primary_key=True, index=True)
    customer_id = Column(Integer, ForeignKey("customers.id"), nullable=False)
    template_id = Column(Integer, ForeignKey("email_templates.id"), nullable=True)
    segment_id = Column(Integer, ForeignKey("customer_segments.id"), nullable=True)
    recipient_email = Column(String(255), nullable=False)
    subject = Column(String(500))
    html_body = Column(Text)
    template_type = Column(String(100))
    recommended_products = Column(JSON)
    personalization_data = Column(JSON)
    status = Column(String(50), default="pending")  # pending, sent, delivered, failed, bounced
    smtp_message_id = Column(String(255))
    error_message = Column(Text)
    sent_at = Column(DateTime)
    created_at = Column(DateTime, server_default=func.now())

    template = relationship("EmailTemplate", back_populates="email_logs")
    engagements = relationship("EmailEngagement", back_populates="email_log")


class EmailAnalytics(Base):
    __tablename__ = "email_analytics"

    id = Column(Integer, primary_key=True, index=True)
    date = Column(DateTime, index=True)
    segment_id = Column(Integer, ForeignKey("customer_segments.id"), nullable=True)
    template_type = Column(String(100))
    emails_sent = Column(Integer, default=0)
    emails_delivered = Column(Integer, default=0)
    emails_opened = Column(Integer, default=0)
    emails_clicked = Column(Integer, default=0)
    emails_converted = Column(Integer, default=0)
    emails_bounced = Column(Integer, default=0)
    emails_unsubscribed = Column(Integer, default=0)
    revenue_attributed = Column(Float, default=0.0)
    open_rate = Column(Float, default=0.0)
    click_rate = Column(Float, default=0.0)
    conversion_rate = Column(Float, default=0.0)
    bounce_rate = Column(Float, default=0.0)
    created_at = Column(DateTime, server_default=func.now())
