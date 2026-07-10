from fastapi import APIRouter, Depends, Query, HTTPException
from sqlalchemy.orm import Session, joinedload
from sqlalchemy import or_, func
from app.db.session import get_db
from app.models.customer import Customer, CustomerProfile, CustomerIdentity
from app.models.transaction import Transaction
from app.models.event import WebsiteEvent
from app.models.review import CustomerReview
from app.models.email import EmailEngagement
from app.models.ml import MLPrediction, Recommendation
from app.models.product import Product
from app.schemas.customer import CustomerListOut, CustomerOut, CustomerDetailOut
from typing import Optional, List
import math

router = APIRouter()


@router.get("/", response_model=CustomerListOut)
def list_customers(
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=500),
    search: Optional[str] = Query(None),
    country: Optional[str] = Query(None),
    city: Optional[str] = Query(None),
    is_active: Optional[bool] = Query(None),
    churn_risk: Optional[str] = Query(None),
    db: Session = Depends(get_db),
):
    query = db.query(Customer)

    if search:
        search_term = f"%{search}%"
        query = query.filter(
            or_(
                Customer.first_name.ilike(search_term),
                Customer.last_name.ilike(search_term),
                Customer.email.ilike(search_term),
                Customer.company.ilike(search_term),
            )
        )
    if country:
        query = query.filter(Customer.country == country)
    if city:
        query = query.filter(Customer.city == city)
    if is_active is not None:
        query = query.filter(Customer.is_active == is_active)
    if churn_risk:
        query = query.join(CustomerProfile).filter(CustomerProfile.churn_risk == churn_risk)

    total = query.count()
    offset = (page - 1) * page_size
    items = query.order_by(Customer.created_at.desc()).offset(offset).limit(page_size).all()

    return CustomerListOut(total=total, page=page, page_size=page_size, items=items)


@router.get("/{customer_id}", response_model=CustomerDetailOut)
def get_customer_detail(customer_id: int, db: Session = Depends(get_db)):
    customer = db.query(Customer).filter(Customer.id == customer_id).first()
    if not customer:
        raise HTTPException(status_code=404, detail="Customer not found")

    profile = db.query(CustomerProfile).filter(
        CustomerProfile.customer_id == customer_id
    ).first()

    identities = db.query(CustomerIdentity).filter(
        CustomerIdentity.customer_id == customer_id
    ).all()

    recent_transactions = db.query(Transaction, Product.name.label("product_name")).join(
        Product, Transaction.product_id == Product.id
    ).filter(Transaction.customer_id == customer_id).order_by(
        Transaction.transaction_date.desc()
    ).limit(10).all()
    txn_list = []
    for txn, pname in recent_transactions:
        d = {
            "id": txn.id,
            "transaction_id": txn.transaction_id,
            "product_id": txn.product_id,
            "product_name": pname,
            "quantity": txn.quantity,
            "total_amount": txn.total_amount,
            "channel": txn.channel,
            "status": txn.status,
            "transaction_date": txn.transaction_date.isoformat() if txn.transaction_date else None,
        }
        txn_list.append(d)

    recent_events = db.query(WebsiteEvent).filter(
        WebsiteEvent.customer_id == customer_id
    ).order_by(WebsiteEvent.event_timestamp.desc()).limit(20).all()
    event_list = [
        {
            "id": e.id,
            "event_type": e.event_type,
            "page_title": e.page_title,
            "category": e.category,
            "device_type": e.device_type,
            "event_timestamp": e.event_timestamp.isoformat() if e.event_timestamp else None,
        }
        for e in recent_events
    ]

    recent_reviews = db.query(CustomerReview, Product.name.label("pname")).join(
        Product, CustomerReview.product_id == Product.id
    ).filter(CustomerReview.customer_id == customer_id).order_by(
        CustomerReview.review_date.desc()
    ).limit(10).all()
    review_list = [
        {
            "id": r.id,
            "product_name": pname,
            "rating": r.rating,
            "title": r.title,
            "review_text": r.review_text,
            "sentiment_label": r.sentiment_label,
            "sentiment_score": r.sentiment_score,
            "review_date": r.review_date.isoformat() if r.review_date else None,
        }
        for r, pname in recent_reviews
    ]

    engagements = db.query(EmailEngagement).filter(
        EmailEngagement.customer_id == customer_id
    ).order_by(EmailEngagement.sent_at.desc()).limit(10).all()
    eng_list = [
        {
            "id": e.id,
            "subject": e.subject,
            "template_type": e.template_type,
            "is_delivered": e.is_delivered,
            "is_opened": e.is_opened,
            "is_clicked": e.is_clicked,
            "sent_at": e.sent_at.isoformat() if e.sent_at else None,
        }
        for e in engagements
    ]

    predictions = db.query(MLPrediction).filter(
        MLPrediction.customer_id == customer_id
    ).order_by(MLPrediction.predicted_at.desc()).all()
    pred_list = [
        {
            "prediction_type": p.prediction_type,
            "prediction_value": p.prediction_value,
            "prediction_label": p.prediction_label,
            "confidence": p.confidence,
            "predicted_at": p.predicted_at.isoformat() if p.predicted_at else None,
        }
        for p in predictions
    ]

    recs = db.query(Recommendation, Product).join(
        Product, Recommendation.product_id == Product.id
    ).filter(Recommendation.customer_id == customer_id).order_by(
        Recommendation.score.desc()
    ).limit(5).all()
    rec_list = [
        {
            "product_id": r.product_id,
            "product_name": p.name,
            "product_category": p.category,
            "product_price": p.price,
            "product_image_url": p.image_url,
            "score": r.score,
            "reason": r.reason,
            "rank": r.rank,
        }
        for r, p in recs
    ]

    return CustomerDetailOut(
        customer=customer,
        profile=profile,
        identities=identities,
        recent_transactions=txn_list,
        recent_events=event_list,
        recent_reviews=review_list,
        email_engagements=eng_list,
        predictions=pred_list,
        recommendations=rec_list,
    )
