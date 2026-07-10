from sqlalchemy import Column, Integer, String, Float, DateTime, ForeignKey, Text, Boolean, JSON
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.db.base import Base


class CustomerSegment(Base):
    __tablename__ = "customer_segments"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(255), nullable=False)
    description = Column(Text)
    filter_logic = Column(String(10), default="AND")  # AND / OR
    filters = Column(JSON)  # list of filter dicts
    customer_count = Column(Integer, default=0)
    is_active = Column(Boolean, default=True)
    is_dynamic = Column(Boolean, default=True)
    last_computed_at = Column(DateTime)
    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now())

    rules = relationship("SegmentRule", back_populates="segment", cascade="all, delete-orphan")
    members = relationship("SegmentCustomer", back_populates="segment", cascade="all, delete-orphan")
    email_logs = relationship("EmailLog", back_populates=None)


class SegmentRule(Base):
    __tablename__ = "segment_rules"

    id = Column(Integer, primary_key=True, index=True)
    segment_id = Column(Integer, ForeignKey("customer_segments.id"), nullable=False)
    field = Column(String(100), nullable=False)
    operator = Column(String(50), nullable=False)  # eq, neq, gt, gte, lt, lte, in, between, contains
    value = Column(String(500))
    value2 = Column(String(500))  # for between operator
    data_type = Column(String(50), default="string")  # string, number, date, list
    created_at = Column(DateTime, server_default=func.now())

    segment = relationship("CustomerSegment", back_populates="rules")


class SegmentCustomer(Base):
    __tablename__ = "segment_customers"

    id = Column(Integer, primary_key=True, index=True)
    segment_id = Column(Integer, ForeignKey("customer_segments.id"), nullable=False)
    customer_id = Column(Integer, ForeignKey("customers.id"), nullable=False)
    added_at = Column(DateTime, server_default=func.now())

    segment = relationship("CustomerSegment", back_populates="members")
    customer = relationship("Customer", back_populates="segment_memberships")
