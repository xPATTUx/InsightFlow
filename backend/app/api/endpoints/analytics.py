from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from sqlalchemy import func
from app.db.session import get_db
from app.models.email import EmailLog, EmailEngagement, EmailAnalytics
from app.models.segment import CustomerSegment
from datetime import datetime, timedelta
from typing import Optional

router = APIRouter()


@router.get("/overview")
def get_email_analytics_overview(
    days: int = Query(30, ge=1, le=365),
    segment_id: Optional[int] = None,
    template_type: Optional[str] = None,
    db: Session = Depends(get_db),
):
    start_date = datetime.utcnow() - timedelta(days=days)

    query = db.query(EmailLog)
    if segment_id:
        query = query.filter(EmailLog.segment_id == segment_id)
    if template_type:
        query = query.filter(EmailLog.template_type == template_type)
    query = query.filter(EmailLog.created_at >= start_date)

    sent = query.filter(EmailLog.status.in_(["sent", "delivered"])).count()
    delivered = query.filter(EmailLog.status == "delivered").count()
    failed = query.filter(EmailLog.status == "failed").count()

    eng_query = db.query(EmailEngagement).filter(EmailEngagement.sent_at >= start_date)
    if template_type:
        eng_query = eng_query.filter(EmailEngagement.template_type == template_type)

    opened = eng_query.filter(EmailEngagement.is_opened == True).count()
    clicked = eng_query.filter(EmailEngagement.is_clicked == True).count()
    converted = eng_query.filter(EmailEngagement.is_converted == True).count()
    bounced = eng_query.filter(EmailEngagement.is_bounced == True).count()
    unsubscribed = eng_query.filter(EmailEngagement.is_unsubscribed == True).count()

    revenue = eng_query.with_entities(
        func.sum(EmailEngagement.revenue_attributed)
    ).scalar() or 0.0

    open_rate = (opened / sent * 100) if sent > 0 else 0.0
    ctr = (clicked / sent * 100) if sent > 0 else 0.0
    conversion_rate = (converted / sent * 100) if sent > 0 else 0.0
    bounce_rate = (bounced / sent * 100) if sent > 0 else 0.0

    return {
        "emails_sent": sent,
        "emails_delivered": delivered,
        "emails_failed": failed,
        "emails_opened": opened,
        "emails_clicked": clicked,
        "emails_converted": converted,
        "emails_bounced": bounced,
        "emails_unsubscribed": unsubscribed,
        "revenue_attributed": round(float(revenue), 2),
        "open_rate": round(open_rate, 2),
        "click_rate": round(ctr, 2),
        "conversion_rate": round(conversion_rate, 2),
        "bounce_rate": round(bounce_rate, 2),
    }


@router.get("/trends")
def get_email_trends(
    days: int = Query(30, ge=7, le=365),
    template_type: Optional[str] = None,
    db: Session = Depends(get_db),
):
    """Daily trends for opens, clicks over the last N days."""
    start_date = datetime.utcnow() - timedelta(days=days)
    trends = []
    for i in range(days):
        day = start_date + timedelta(days=i)
        day_start = day.replace(hour=0, minute=0, second=0, microsecond=0)
        day_end = day.replace(hour=23, minute=59, second=59)

        query = db.query(EmailEngagement).filter(
            EmailEngagement.sent_at >= day_start,
            EmailEngagement.sent_at <= day_end,
        )
        if template_type:
            query = query.filter(EmailEngagement.template_type == template_type)

        sent_count = query.count()
        opened_count = query.filter(EmailEngagement.is_opened == True).count()
        clicked_count = query.filter(EmailEngagement.is_clicked == True).count()

        trends.append({
            "date": day_start.strftime("%Y-%m-%d"),
            "sent": sent_count,
            "opened": opened_count,
            "clicked": clicked_count,
            "open_rate": round((opened_count / sent_count * 100) if sent_count > 0 else 0.0, 2),
            "click_rate": round((clicked_count / sent_count * 100) if sent_count > 0 else 0.0, 2),
        })

    return {"trends": trends}


@router.get("/by-segment")
def get_analytics_by_segment(db: Session = Depends(get_db)):
    """Performance breakdown by segment."""
    segments = db.query(CustomerSegment).filter(CustomerSegment.is_active == True).all()
    results = []
    for seg in segments:
        logs = db.query(EmailLog).filter(EmailLog.segment_id == seg.id)
        sent = logs.count()
        eng = db.query(EmailEngagement).join(
            EmailLog, EmailEngagement.email_log_id == EmailLog.id
        ).filter(EmailLog.segment_id == seg.id)
        opened = eng.filter(EmailEngagement.is_opened == True).count()
        clicked = eng.filter(EmailEngagement.is_clicked == True).count()
        revenue = eng.with_entities(
            func.sum(EmailEngagement.revenue_attributed)
        ).scalar() or 0.0

        results.append({
            "segment_id": seg.id,
            "segment_name": seg.name,
            "emails_sent": sent,
            "opened": opened,
            "clicked": clicked,
            "revenue": round(float(revenue), 2),
            "open_rate": round((opened / sent * 100) if sent > 0 else 0.0, 2),
            "click_rate": round((clicked / sent * 100) if sent > 0 else 0.0, 2),
        })
    return {"segments": results}


@router.get("/by-template")
def get_analytics_by_template(db: Session = Depends(get_db)):
    """Performance breakdown by template type."""
    template_types = db.query(EmailLog.template_type).distinct().all()
    results = []
    for (ttype,) in template_types:
        if not ttype:
            continue
        logs = db.query(EmailLog).filter(EmailLog.template_type == ttype)
        sent = logs.count()
        eng = db.query(EmailEngagement).filter(EmailEngagement.template_type == ttype)
        opened = eng.filter(EmailEngagement.is_opened == True).count()
        clicked = eng.filter(EmailEngagement.is_clicked == True).count()
        revenue = eng.with_entities(
            func.sum(EmailEngagement.revenue_attributed)
        ).scalar() or 0.0

        results.append({
            "template_type": ttype,
            "emails_sent": sent,
            "opened": opened,
            "clicked": clicked,
            "revenue": round(float(revenue), 2),
            "open_rate": round((opened / sent * 100) if sent > 0 else 0.0, 2),
            "click_rate": round((clicked / sent * 100) if sent > 0 else 0.0, 2),
        })
    return {"templates": results}
