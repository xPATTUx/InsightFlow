from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from app.db.session import get_db
from app.models.segment import CustomerSegment, SegmentRule, SegmentCustomer
from app.schemas.segment import (
    CustomerSegmentCreate, CustomerSegmentUpdate,
    CustomerSegmentOut, SegmentPreviewOut,
)
from app.services.segmentation import SegmentationService
from typing import List

router = APIRouter()


@router.get("/", response_model=List[CustomerSegmentOut])
def list_segments(db: Session = Depends(get_db)):
    return db.query(CustomerSegment).filter(
        CustomerSegment.is_active == True
    ).order_by(CustomerSegment.created_at.desc()).all()


@router.post("/", response_model=CustomerSegmentOut)
def create_segment(payload: CustomerSegmentCreate, db: Session = Depends(get_db)):
    svc = SegmentationService(db)
    return svc.create_segment(payload)


@router.get("/{segment_id}", response_model=CustomerSegmentOut)
def get_segment(segment_id: int, db: Session = Depends(get_db)):
    seg = db.query(CustomerSegment).filter(CustomerSegment.id == segment_id).first()
    if not seg:
        raise HTTPException(status_code=404, detail="Segment not found")
    return seg


@router.put("/{segment_id}", response_model=CustomerSegmentOut)
def update_segment(
    segment_id: int, payload: CustomerSegmentUpdate, db: Session = Depends(get_db)
):
    svc = SegmentationService(db)
    return svc.update_segment(segment_id, payload)


@router.delete("/{segment_id}")
def delete_segment(segment_id: int, db: Session = Depends(get_db)):
    seg = db.query(CustomerSegment).filter(CustomerSegment.id == segment_id).first()
    if not seg:
        raise HTTPException(status_code=404, detail="Segment not found")
    seg.is_active = False
    db.commit()
    return {"status": "deleted"}


@router.post("/{segment_id}/compute")
def compute_segment(segment_id: int, db: Session = Depends(get_db)):
    svc = SegmentationService(db)
    count = svc.compute_segment_members(segment_id)
    return {"status": "computed", "customer_count": count}


@router.get("/{segment_id}/preview", response_model=SegmentPreviewOut)
def preview_segment(
    segment_id: int,
    limit: int = Query(20, le=100),
    db: Session = Depends(get_db),
):
    svc = SegmentationService(db)
    customers = svc.preview_segment(segment_id, limit)
    return SegmentPreviewOut(total=len(customers), customers=customers)


@router.get("/{segment_id}/customers")
def get_segment_customers(
    segment_id: int,
    page: int = Query(1, ge=1),
    page_size: int = Query(50, le=500),
    db: Session = Depends(get_db),
):
    seg = db.query(CustomerSegment).filter(CustomerSegment.id == segment_id).first()
    if not seg:
        raise HTTPException(status_code=404, detail="Segment not found")

    from app.models.customer import Customer
    rows = db.query(SegmentCustomer, Customer).join(
        Customer, SegmentCustomer.customer_id == Customer.id
    ).filter(SegmentCustomer.segment_id == segment_id)

    total = rows.count()
    offset = (page - 1) * page_size
    rows = rows.offset(offset).limit(page_size).all()

    return {
        "total": total,
        "page": page,
        "page_size": page_size,
        "items": [
            {
                "id": c.id,
                "name": f"{c.first_name} {c.last_name}",
                "email": c.email,
                "city": c.city,
                "country": c.country,
                "added_at": sc.added_at.isoformat() if sc.added_at else None,
            }
            for sc, c in rows
        ],
    }
