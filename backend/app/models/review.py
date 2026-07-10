from sqlalchemy import Column, Integer, String, Float, DateTime, ForeignKey, Text, Boolean
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.db.base import Base


class CustomerReview(Base):
    __tablename__ = "customer_reviews"

    id = Column(Integer, primary_key=True, index=True)
    customer_id = Column(Integer, ForeignKey("customers.id"), nullable=False)
    product_id = Column(Integer, ForeignKey("products.id"), nullable=False)
    transaction_id = Column(String(100))
    rating = Column(Integer, nullable=False)  # 1-5
    title = Column(String(255))
    review_text = Column(Text)
    sentiment_score = Column(Float)   # -1 to 1
    sentiment_label = Column(String(20))  # positive, neutral, negative
    is_verified = Column(Boolean, default=True)
    helpful_votes = Column(Integer, default=0)
    review_date = Column(DateTime, nullable=False)
    created_at = Column(DateTime, server_default=func.now())

    customer = relationship("Customer", back_populates="reviews")
    product = relationship("Product", back_populates="reviews")
