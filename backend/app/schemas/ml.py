from pydantic import BaseModel
from typing import Optional, List, Dict, Any
from datetime import datetime


class MLModelOut(BaseModel):
    id: int
    name: str
    model_type: str
    version: str
    algorithm: Optional[str]
    parameters: Optional[Dict]
    metrics: Optional[Dict]
    feature_importance: Optional[Dict]
    is_active: bool
    is_trained: bool
    training_samples: Optional[int]
    training_duration_seconds: Optional[float]
    trained_at: Optional[datetime]

    class Config:
        from_attributes = True


class MLPredictionOut(BaseModel):
    id: int
    customer_id: int
    model_id: int
    prediction_type: str
    prediction_value: Optional[float]
    prediction_label: Optional[str]
    confidence: Optional[float]
    predicted_at: datetime
    customer_name: Optional[str] = None

    class Config:
        from_attributes = True


class RecommendationOut(BaseModel):
    id: int
    customer_id: int
    product_id: int
    score: float
    reason: Optional[str]
    rank: Optional[int]
    product_name: Optional[str] = None
    product_category: Optional[str] = None
    product_price: Optional[float] = None
    product_image_url: Optional[str] = None

    class Config:
        from_attributes = True


class MLPipelineRequest(BaseModel):
    run_churn: bool = True
    run_recommendations: bool = True
    run_sentiment: bool = True
    run_anomaly: bool = True
    run_ltv: bool = True
    churn_threshold: float = 0.5
    recommendation_count: int = 5


class MLPipelineResponse(BaseModel):
    status: str
    message: str
    models_trained: List[str]
    predictions_generated: int
    recommendations_generated: int
    duration_seconds: float
