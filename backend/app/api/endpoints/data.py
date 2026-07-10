from fastapi import APIRouter, Depends, BackgroundTasks, Query
from sqlalchemy.orm import Session
from sqlalchemy import func
from app.db.session import get_db
from app.models.customer import Customer
from app.models.product import Product
from app.models.transaction import Transaction
from app.models.event import WebsiteEvent
from app.models.review import CustomerReview
from app.models.email import EmailEngagement
from app.models.log import ProcessingLog
from app.schemas.log import ProcessingLogOut
from typing import List, Optional
import threading

router = APIRouter()


def _run_generation(customer_count: int, include_all: bool):
    """Run data generation in background."""
    from app.db.base import SessionLocal
    from app.services.data_generator import DataGeneratorService
    db = SessionLocal()
    try:
        svc = DataGeneratorService(db)
        svc.generate_all(customer_count=customer_count)
    finally:
        db.close()


def _run_processing():
    """Run data processing in background."""
    from app.db.base import SessionLocal
    from app.services.data_processor import DataProcessorService
    db = SessionLocal()
    try:
        svc = DataProcessorService(db)
        svc.run_full_pipeline()
    finally:
        db.close()


@router.post("/generate")
def generate_data(
    customer_count: int = Query(500, ge=100, le=5000),
    background_tasks: BackgroundTasks = None,
    db: Session = Depends(get_db),
):
    """Trigger enterprise data generation."""
    thread = threading.Thread(target=_run_generation, args=(customer_count, True))
    thread.daemon = True
    thread.start()
    return {
        "status": "started",
        "message": f"Generating dataset with ~{customer_count} customers. Check processing logs for progress.",
    }


@router.post("/process")
def run_processing(db: Session = Depends(get_db)):
    """Run the full data processing pipeline."""
    thread = threading.Thread(target=_run_processing)
    thread.daemon = True
    thread.start()
    return {
        "status": "started",
        "message": "Data processing pipeline started. Check logs for progress.",
    }


@router.get("/stats")
def get_data_stats(db: Session = Depends(get_db)):
    """Return overview stats for all data tables."""
    customers = db.query(Customer).count()
    products = db.query(Product).count()
    transactions = db.query(Transaction).count()
    events = db.query(WebsiteEvent).count()
    reviews = db.query(CustomerReview).count()
    engagements = db.query(EmailEngagement).count()
    duplicates = db.query(Customer).filter(Customer.is_duplicate == True).count()

    from app.models.customer import CustomerProfile
    golden = db.query(CustomerProfile).filter(CustomerProfile.is_golden == True).count()

    revenue = db.query(func.sum(Transaction.total_amount)).filter(
        Transaction.status == "completed"
    ).scalar() or 0.0

    return {
        "customers": customers,
        "products": products,
        "transactions": transactions,
        "website_events": events,
        "reviews": reviews,
        "email_engagements": engagements,
        "duplicates_found": duplicates,
        "golden_profiles": golden,
        "total_revenue": round(float(revenue), 2),
    }


@router.get("/customers")
def get_customers_table(
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=500),
    db: Session = Depends(get_db),
):
    total = db.query(Customer).count()
    offset = (page - 1) * page_size
    items = db.query(Customer).order_by(Customer.created_at.desc()).offset(offset).limit(page_size).all()
    return {
        "total": total, "page": page, "page_size": page_size,
        "items": [
            {
                "id": c.id, "external_id": c.external_id,
                "name": f"{c.first_name} {c.last_name}",
                "email": c.email, "phone": c.phone,
                "city": c.city, "country": c.country,
                "source": c.source, "is_active": c.is_active,
                "is_duplicate": c.is_duplicate,
                "created_at": c.created_at.isoformat() if c.created_at else None,
            }
            for c in items
        ]
    }


@router.get("/products")
def get_products_table(
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=500),
    db: Session = Depends(get_db),
):
    total = db.query(Product).count()
    offset = (page - 1) * page_size
    items = db.query(Product).offset(offset).limit(page_size).all()
    return {
        "total": total, "page": page, "page_size": page_size,
        "items": [
            {
                "id": p.id, "sku": p.sku, "name": p.name,
                "category": p.category, "brand": p.brand,
                "price": p.price, "stock_quantity": p.stock_quantity,
                "rating": p.rating, "review_count": p.review_count,
            }
            for p in items
        ]
    }


@router.get("/transactions")
def get_transactions_table(
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=500),
    db: Session = Depends(get_db),
):
    from app.models.product import Product as P
    total = db.query(Transaction).count()
    offset = (page - 1) * page_size
    rows = db.query(Transaction, Customer, P).join(
        Customer, Transaction.customer_id == Customer.id
    ).join(P, Transaction.product_id == P.id).order_by(
        Transaction.transaction_date.desc()
    ).offset(offset).limit(page_size).all()

    return {
        "total": total, "page": page, "page_size": page_size,
        "items": [
            {
                "id": t.id, "transaction_id": t.transaction_id,
                "customer_name": f"{c.first_name} {c.last_name}",
                "product_name": p.name, "category": p.category,
                "quantity": t.quantity, "total_amount": t.total_amount,
                "payment_method": t.payment_method, "channel": t.channel,
                "status": t.status,
                "transaction_date": t.transaction_date.isoformat() if t.transaction_date else None,
            }
            for t, c, p in rows
        ]
    }


@router.get("/events")
def get_events_table(
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=500),
    db: Session = Depends(get_db),
):
    total = db.query(WebsiteEvent).count()
    offset = (page - 1) * page_size
    items = db.query(WebsiteEvent).order_by(
        WebsiteEvent.event_timestamp.desc()
    ).offset(offset).limit(page_size).all()
    return {
        "total": total, "page": page, "page_size": page_size,
        "items": [
            {
                "id": e.id, "event_id": e.event_id, "customer_id": e.customer_id,
                "event_type": e.event_type, "page_title": e.page_title,
                "category": e.category, "device_type": e.device_type,
                "country": e.country,
                "event_timestamp": e.event_timestamp.isoformat() if e.event_timestamp else None,
            }
            for e in items
        ]
    }


@router.get("/reviews")
def get_reviews_table(
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=500),
    db: Session = Depends(get_db),
):
    from app.models.product import Product as P
    total = db.query(CustomerReview).count()
    offset = (page - 1) * page_size
    rows = db.query(CustomerReview, Customer, P).join(
        Customer, CustomerReview.customer_id == Customer.id
    ).join(P, CustomerReview.product_id == P.id).order_by(
        CustomerReview.review_date.desc()
    ).offset(offset).limit(page_size).all()

    return {
        "total": total, "page": page, "page_size": page_size,
        "items": [
            {
                "id": r.id, "customer_name": f"{c.first_name} {c.last_name}",
                "product_name": p.name, "category": p.category,
                "rating": r.rating, "title": r.title,
                "sentiment_label": r.sentiment_label,
                "review_date": r.review_date.isoformat() if r.review_date else None,
            }
            for r, c, p in rows
        ]
    }


@router.get("/email-engagements")
def get_email_engagements_table(
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=500),
    db: Session = Depends(get_db),
):
    total = db.query(EmailEngagement).count()
    offset = (page - 1) * page_size
    rows = db.query(EmailEngagement, Customer).join(
        Customer, EmailEngagement.customer_id == Customer.id
    ).order_by(EmailEngagement.sent_at.desc()).offset(offset).limit(page_size).all()

    return {
        "total": total, "page": page, "page_size": page_size,
        "items": [
            {
                "id": e.id, "customer_name": f"{c.first_name} {c.last_name}",
                "subject": e.subject, "template_type": e.template_type,
                "is_delivered": e.is_delivered, "is_opened": e.is_opened,
                "is_clicked": e.is_clicked,
                "sent_at": e.sent_at.isoformat() if e.sent_at else None,
            }
            for e, c in rows
        ]
    }


@router.get("/logs", response_model=List[ProcessingLogOut])
def get_processing_logs(
    stage: Optional[str] = None,
    limit: int = Query(50, le=200),
    db: Session = Depends(get_db),
):
    query = db.query(ProcessingLog)
    if stage:
        query = query.filter(ProcessingLog.stage == stage)
    return query.order_by(ProcessingLog.started_at.desc()).limit(limit).all()
