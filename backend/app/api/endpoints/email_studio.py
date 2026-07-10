from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from app.db.session import get_db
from app.models.email import EmailTemplate, EmailLog
from app.models.customer import Customer
from app.schemas.email import EmailCampaignRequest, EmailSendResponse
from app.services.email_service import EmailService
from typing import List, Optional
import threading

router = APIRouter()


def _send_emails_background(log_ids: List[int]):
    from app.db.base import SessionLocal
    from app.services.email_service import EmailService
    db = SessionLocal()
    try:
        svc = EmailService(db)
        svc.send_batch(log_ids)
    finally:
        db.close()


@router.get("/templates")
def list_templates(db: Session = Depends(get_db)):
    templates = db.query(EmailTemplate).filter(EmailTemplate.is_active == True).all()
    return [
        {
            "id": t.id,
            "name": t.name,
            "template_type": t.template_type,
            "subject_template": t.subject_template,
            "variables": t.variables,
        }
        for t in templates
    ]


@router.post("/generate")
def generate_emails(payload: EmailCampaignRequest, db: Session = Depends(get_db)):
    """Generate personalized emails for customers or a segment."""
    svc = EmailService(db)
    log_ids = svc.generate_personalized_emails(
        customer_ids=payload.customer_ids,
        segment_id=payload.segment_id,
        template_type=payload.template_type,
    )
    return {
        "status": "generated",
        "total_generated": len(log_ids),
        "email_log_ids": log_ids,
        "message": f"Generated {len(log_ids)} personalized emails. Preview below or click Send.",
    }


@router.post("/send")
def send_emails(payload: EmailCampaignRequest, db: Session = Depends(get_db)):
    """Generate and send personalized emails."""
    svc = EmailService(db)
    log_ids = svc.generate_personalized_emails(
        customer_ids=payload.customer_ids,
        segment_id=payload.segment_id,
        template_type=payload.template_type,
    )
    if not log_ids:
        raise HTTPException(status_code=400, detail="No customers found to email.")

    thread = threading.Thread(target=_send_emails_background, args=(log_ids,))
    thread.daemon = True
    thread.start()

    return EmailSendResponse(
        total_generated=len(log_ids),
        total_sent=0,
        total_failed=0,
        email_log_ids=log_ids,
        message=f"Sending {len(log_ids)} emails in background. Check email logs for status.",
    )


@router.get("/preview/{log_id}")
def preview_email(log_id: int, db: Session = Depends(get_db)):
    log = db.query(EmailLog).filter(EmailLog.id == log_id).first()
    if not log:
        raise HTTPException(status_code=404, detail="Email log not found")
    customer = db.query(Customer).filter(Customer.id == log.customer_id).first()
    return {
        "id": log.id,
        "recipient_email": log.recipient_email,
        "customer_name": f"{customer.first_name} {customer.last_name}" if customer else "Unknown",
        "subject": log.subject,
        "template_type": log.template_type,
        "html_body": log.html_body,
        "recommended_products": log.recommended_products,
        "personalization_data": log.personalization_data,
        "status": log.status,
    }


@router.get("/logs")
def get_email_logs(
    page: int = Query(1, ge=1),
    page_size: int = Query(50, le=500),
    status: Optional[str] = None,
    template_type: Optional[str] = None,
    segment_id: Optional[int] = None,
    db: Session = Depends(get_db),
):
    query = db.query(EmailLog, Customer).join(
        Customer, EmailLog.customer_id == Customer.id
    )
    if status:
        query = query.filter(EmailLog.status == status)
    if template_type:
        query = query.filter(EmailLog.template_type == template_type)
    if segment_id:
        query = query.filter(EmailLog.segment_id == segment_id)

    total = query.count()
    offset = (page - 1) * page_size
    rows = query.order_by(EmailLog.created_at.desc()).offset(offset).limit(page_size).all()

    return {
        "total": total,
        "page": page,
        "page_size": page_size,
        "items": [
            {
                "id": log.id,
                "customer_id": log.customer_id,
                "customer_name": f"{c.first_name} {c.last_name}",
                "recipient_email": log.recipient_email,
                "subject": log.subject,
                "template_type": log.template_type,
                "status": log.status,
                "sent_at": log.sent_at.isoformat() if log.sent_at else None,
                "created_at": log.created_at.isoformat() if log.created_at else None,
            }
            for log, c in rows
        ],
    }
