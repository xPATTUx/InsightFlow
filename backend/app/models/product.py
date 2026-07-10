from sqlalchemy import Column, Integer, String, Float, Boolean, Text, JSON, DateTime
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.db.base import Base


class Product(Base):
    __tablename__ = "products"

    id = Column(Integer, primary_key=True, index=True)
    sku = Column(String(100), unique=True, index=True)
    name = Column(String(255), nullable=False)
    description = Column(Text)
    category = Column(String(100), index=True)
    sub_category = Column(String(100))
    brand = Column(String(100))
    price = Column(Float, nullable=False)
    cost = Column(Float)
    margin = Column(Float)
    stock_quantity = Column(Integer, default=0)
    image_url = Column(String(500))
    tags = Column(JSON)
    rating = Column(Float, default=0.0)
    review_count = Column(Integer, default=0)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now())

    # Relationships
    transaction_items = relationship("Transaction", back_populates="product")
    reviews = relationship("CustomerReview", back_populates="product")
    recommendations = relationship("Recommendation", back_populates="product")
