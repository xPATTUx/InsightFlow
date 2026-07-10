from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from sqlalchemy import func, text
from app.db.session import get_db
from app.models.customer import Customer, CustomerProfile
from app.models.transaction import Transaction
from app.models.segment import CustomerSegment
from app.models.email import EmailLog
from app.models.product import Product
from app.schemas.dashboard import DashboardKPIs, DashboardCharts, ChartDataPoint
from datetime import datetime, timedelta
from typing import List
import calendar

router = APIRouter()


@router.get("/kpis", response_model=DashboardKPIs)
def get_kpis(db: Session = Depends(get_db)):
    total_customers = db.query(Customer).filter(Customer.is_active == True).count()

    revenue_result = db.query(func.sum(Transaction.total_amount)).filter(
        Transaction.status == "completed"
    ).scalar() or 0.0

    unified_profiles = db.query(CustomerProfile).filter(
        CustomerProfile.is_golden == True
    ).count()

    active_segments = db.query(CustomerSegment).filter(
        CustomerSegment.is_active == True
    ).count()

    emails_sent = db.query(EmailLog).filter(
        EmailLog.status.in_(["sent", "delivered"])
    ).count()

    ltv_result = db.query(func.avg(CustomerProfile.lifetime_value)).scalar() or 0.0

    eng_result = db.query(func.avg(CustomerProfile.engagement_score)).scalar() or 0.0

    high_churn = db.query(CustomerProfile).filter(
        CustomerProfile.churn_risk == "high"
    ).count()

    total_transactions = db.query(Transaction).filter(
        Transaction.status == "completed"
    ).count()

    aov_result = db.query(func.avg(Transaction.total_amount)).filter(
        Transaction.status == "completed"
    ).scalar() or 0.0

    total_products = db.query(Product).filter(Product.is_active == True).count()

    data_processed = unified_profiles > 0

    return DashboardKPIs(
        total_customers=total_customers,
        total_revenue=round(float(revenue_result), 2),
        unified_profiles=unified_profiles,
        active_segments=active_segments,
        emails_sent=emails_sent,
        avg_ltv=round(float(ltv_result), 2),
        avg_engagement_score=round(float(eng_result), 2),
        high_churn_customers=high_churn,
        total_transactions=total_transactions,
        avg_order_value=round(float(aov_result), 2),
        total_products=total_products,
        data_processed=data_processed,
    )


@router.get("/charts", response_model=DashboardCharts)
def get_charts(db: Session = Depends(get_db)):
    # Customer Growth - last 12 months
    customer_growth = []
    revenue_trend = []
    now = datetime.utcnow()
    for i in range(11, -1, -1):
        month_start = (now.replace(day=1) - timedelta(days=30 * i)).replace(day=1)
        month_end = month_start.replace(
            day=calendar.monthrange(month_start.year, month_start.month)[1],
            hour=23, minute=59, second=59
        )
        label = month_start.strftime("%b %Y")

        count = db.query(Customer).filter(
            Customer.created_at >= month_start,
            Customer.created_at <= month_end,
        ).count()
        customer_growth.append(ChartDataPoint(label=label, value=count))

        rev = db.query(func.sum(Transaction.total_amount)).filter(
            Transaction.transaction_date >= month_start,
            Transaction.transaction_date <= month_end,
            Transaction.status == "completed",
        ).scalar() or 0.0
        revenue_trend.append(ChartDataPoint(label=label, value=round(float(rev), 2)))

    # Segment distribution
    segments = db.query(
        CustomerSegment.name, CustomerSegment.customer_count
    ).filter(CustomerSegment.is_active == True).all()
    segment_distribution = [
        ChartDataPoint(label=s.name, value=s.customer_count) for s in segments
    ]

    # Churn distribution
    churn_buckets = [
        ("Low (<0.3)", 0.0, 0.3),
        ("Medium (0.3-0.6)", 0.3, 0.6),
        ("High (>0.6)", 0.6, 1.1),
    ]
    churn_distribution = []
    for label, low, high in churn_buckets:
        cnt = db.query(CustomerProfile).filter(
            CustomerProfile.churn_score >= low,
            CustomerProfile.churn_score < high,
        ).count()
        churn_distribution.append(ChartDataPoint(label=label, value=cnt))

    # Email performance - last 30 days
    thirty_days_ago = now - timedelta(days=30)
    sent = db.query(EmailLog).filter(EmailLog.created_at >= thirty_days_ago).count()
    delivered = db.query(EmailLog).filter(
        EmailLog.status == "delivered", EmailLog.created_at >= thirty_days_ago
    ).count()
    email_performance = [
        ChartDataPoint(label="Sent", value=sent),
        ChartDataPoint(label="Delivered", value=delivered),
    ]

    # Top categories by revenue
    from app.models.product import Product
    from sqlalchemy import join
    cat_revenue = db.query(
        Product.category,
        func.sum(Transaction.total_amount).label("revenue")
    ).join(Transaction, Transaction.product_id == Product.id).filter(
        Transaction.status == "completed"
    ).group_by(Product.category).order_by(
        func.sum(Transaction.total_amount).desc()
    ).limit(6).all()
    top_categories = [
        ChartDataPoint(label=r.category or "Unknown", value=round(float(r.revenue), 2))
        for r in cat_revenue
    ]

    # Channel distribution
    channel_data = db.query(
        Transaction.channel,
        func.count(Transaction.id).label("cnt")
    ).group_by(Transaction.channel).all()
    channel_distribution = [
        ChartDataPoint(label=r.channel or "Unknown", value=r.cnt)
        for r in channel_data
    ]

    return DashboardCharts(
        customer_growth=customer_growth,
        revenue_trend=revenue_trend,
        segment_distribution=segment_distribution,
        churn_distribution=churn_distribution,
        email_performance=email_performance,
        top_categories=top_categories,
        channel_distribution=channel_distribution,
    )
