from sqlalchemy import Column, Integer, String, Float, DateTime, ForeignKey, Text, Boolean, JSON
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.db.base import Base


class MLModel(Base):
    __tablename__ = "ml_models"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(255), nullable=False)
    model_type = Column(String(100), nullable=False)  # churn, recommendation, sentiment, anomaly, ltv
    version = Column(String(50), default="1.0")
    algorithm = Column(String(100))
    parameters = Column(JSON)
    metrics = Column(JSON)  # accuracy, precision, recall, f1, etc.
    feature_importance = Column(JSON)
    is_active = Column(Boolean, default=True)
    is_trained = Column(Boolean, default=False)
    training_samples = Column(Integer)
    training_duration_seconds = Column(Float)
    trained_at = Column(DateTime)
    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now())

    predictions = relationship("MLPrediction", back_populates="model")


class MLPrediction(Base):
    __tablename__ = "ml_predictions"

    id = Column(Integer, primary_key=True, index=True)
    customer_id = Column(Integer, ForeignKey("customers.id"), nullable=False)
    model_id = Column(Integer, ForeignKey("ml_models.id"), nullable=False)
    prediction_type = Column(String(100), index=True)  # churn, ltv, anomaly
    prediction_value = Column(Float)
    prediction_label = Column(String(100))
    confidence = Column(Float)
    feature_values = Column(JSON)
    explanation = Column(JSON)  # SHAP values
    predicted_at = Column(DateTime, server_default=func.now())
    created_at = Column(DateTime, server_default=func.now())

    customer = relationship("Customer", back_populates="predictions")
    model = relationship("MLModel", back_populates="predictions")


class Recommendation(Base):
    __tablename__ = "recommendations"

    id = Column(Integer, primary_key=True, index=True)
    customer_id = Column(Integer, ForeignKey("customers.id"), nullable=False)
    product_id = Column(Integer, ForeignKey("products.id"), nullable=False)
    score = Column(Float, default=0.0)
    reason = Column(String(255))  # collaborative, content_based, popular, cross_sell
    rank = Column(Integer)
    is_clicked = Column(Boolean, default=False)
    is_purchased = Column(Boolean, default=False)
    generated_at = Column(DateTime, server_default=func.now())
    created_at = Column(DateTime, server_default=func.now())

    customer = relationship("Customer", back_populates="recommendations")
    product = relationship("Product", back_populates="recommendations")
