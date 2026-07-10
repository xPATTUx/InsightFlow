from sqlalchemy import Column, Integer, String, Float, DateTime, ForeignKey, JSON, Text
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.db.base import Base


class Transaction(Base):
    __tablename__ = "transactions"

    id = Column(Integer, primary_key=True, index=True)
    transaction_id = Column(String(100), unique=True, index=True)
    customer_id = Column(Integer, ForeignKey("customers.id"), nullable=False)
    product_id = Column(Integer, ForeignKey("products.id"), nullable=False)
    quantity = Column(Integer, default=1)
    unit_price = Column(Float, nullable=False)
    total_amount = Column(Float, nullable=False)
    discount_amount = Column(Float, default=0.0)
    tax_amount = Column(Float, default=0.0)
    net_amount = Column(Float)
    currency = Column(String(10), default="USD")
    payment_method = Column(String(50))  # credit_card, paypal, bank_transfer
    channel = Column(String(50))  # web, mobile, store, phone
    status = Column(String(50), default="completed")  # pending, completed, refunded, cancelled
    shipping_city = Column(String(100))
    shipping_country = Column(String(100))
    coupon_code = Column(String(50))
    source = Column(String(100))
    extra_metadata = Column(JSON)
    transaction_date = Column(DateTime, nullable=False)
    created_at = Column(DateTime, server_default=func.now())

    # Relationships
    customer = relationship("Customer", back_populates="transactions")
    product = relationship("Product", back_populates="transaction_items")
