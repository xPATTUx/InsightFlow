from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from sqlalchemy import func
from app.db.session import get_db
from app.models.ml import MLModel, MLPrediction, Recommendation
from app.models.customer import Customer
from app.models.product import Product
from app.schemas.ml import MLModelOut, MLPipelineRequest, MLPipelineResponse
from typing import List, Optional
import threading

router = APIRouter()


def _run_pipeline(request_dict: dict):
    from app.db.base import SessionLocal
    from app.services.ml_service import MLService
    db = SessionLocal()
    try:
        svc = MLService(db)
        svc.run_pipeline(**request_dict)
    finally:
        db.close()


@router.get("/models", response_model=List[MLModelOut])
def list_models(db: Session = Depends(get_db)):
    return db.query(MLModel).order_by(MLModel.model_type).all()


@router.post("/run")
def run_pipeline(payload: MLPipelineRequest, db: Session = Depends(get_db)):
    request_dict = payload.dict()
    thread = threading.Thread(target=_run_pipeline, args=(request_dict,))
    thread.daemon = True
    thread.start()
    return {
        "status": "started",
        "message": "ML pipeline started. Results will appear in predictions tables when complete.",
    }


@router.get("/predictions")
def get_predictions(
    prediction_type: Optional[str] = Query(None),
    page: int = Query(1, ge=1),
    page_size: int = Query(50, le=500),
    db: Session = Depends(get_db),
):
    query = db.query(MLPrediction, Customer).join(
        Customer, MLPrediction.customer_id == Customer.id
    )
    if prediction_type:
        query = query.filter(MLPrediction.prediction_type == prediction_type)

    total = query.count()
    offset = (page - 1) * page_size
    rows = query.order_by(MLPrediction.predicted_at.desc()).offset(offset).limit(page_size).all()

    return {
        "total": total,
        "page": page,
        "page_size": page_size,
        "items": [
            {
                "id": p.id,
                "customer_id": p.customer_id,
                "customer_name": f"{c.first_name} {c.last_name}",
                "prediction_type": p.prediction_type,
                "prediction_value": p.prediction_value,
                "prediction_label": p.prediction_label,
                "confidence": p.confidence,
                "predicted_at": p.predicted_at.isoformat() if p.predicted_at else None,
            }
            for p, c in rows
        ],
    }


@router.get("/recommendations")
def get_recommendations(
    customer_id: Optional[int] = Query(None),
    page: int = Query(1, ge=1),
    page_size: int = Query(50, le=500),
    db: Session = Depends(get_db),
):
    query = db.query(Recommendation, Customer, Product).join(
        Customer, Recommendation.customer_id == Customer.id
    ).join(Product, Recommendation.product_id == Product.id)

    if customer_id:
        query = query.filter(Recommendation.customer_id == customer_id)

    total = query.count()
    offset = (page - 1) * page_size
    rows = query.order_by(Recommendation.score.desc()).offset(offset).limit(page_size).all()

    return {
        "total": total,
        "page": page,
        "page_size": page_size,
        "items": [
            {
                "id": r.id,
                "customer_id": r.customer_id,
                "customer_name": f"{c.first_name} {c.last_name}",
                "product_id": r.product_id,
                "product_name": p.name,
                "product_category": p.category,
                "product_price": p.price,
                "product_image_url": p.image_url,
                "score": r.score,
                "reason": r.reason,
                "rank": r.rank,
            }
            for r, c, p in rows
        ],
    }


@router.get("/stats")
def get_ml_stats(db: Session = Depends(get_db)):
    models = db.query(MLModel).all()
    total_predictions = db.query(MLPrediction).count()
    total_recommendations = db.query(Recommendation).count()

    churn_high = db.query(MLPrediction).filter(
        MLPrediction.prediction_type == "churn",
        MLPrediction.prediction_label == "high",
    ).count()

    churn_dist = db.query(
        MLPrediction.prediction_label, func.count(MLPrediction.id)
    ).filter(MLPrediction.prediction_type == "churn").group_by(
        MLPrediction.prediction_label
    ).all()

    sentiment_dist = db.query(
        MLPrediction.prediction_label, func.count(MLPrediction.id)
    ).filter(MLPrediction.prediction_type == "sentiment").group_by(
        MLPrediction.prediction_label
    ).all()

    return {
        "models": [
            {
                "name": m.name,
                "model_type": m.model_type,
                "is_trained": m.is_trained,
                "is_active": m.is_active,
                "metrics": m.metrics,
                "trained_at": m.trained_at.isoformat() if m.trained_at else None,
            }
            for m in models
        ],
        "total_predictions": total_predictions,
        "total_recommendations": total_recommendations,
        "churn_high_risk": churn_high,
        "churn_distribution": [{"label": r[0], "count": r[1]} for r in churn_dist],
        "sentiment_distribution": [{"label": r[0], "count": r[1]} for r in sentiment_dist],
    }
