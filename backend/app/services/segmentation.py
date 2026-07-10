"""
Customer Segmentation Service
Executes dynamic rule-based segmentation with AND/OR logic.
"""
from datetime import datetime, timedelta
from typing import List, Dict, Any, Optional
from sqlalchemy.orm import Session
from sqlalchemy import and_, or_
from fastapi import HTTPException

from app.models.customer import Customer, CustomerProfile
from app.models.segment import CustomerSegment, SegmentRule, SegmentCustomer
from app.schemas.segment import CustomerSegmentCreate, CustomerSegmentUpdate


class SegmentationService:
    def __init__(self, db: Session):
        self.db = db

    # ── Operator helpers ─────────────────────────────────────────────────

    def _build_customer_filter(self, rule: SegmentRule):
        """Map a SegmentRule to a SQLAlchemy filter on Customer or CustomerProfile."""
        CUSTOMER_FIELDS = {
            "age": Customer.age,
            "gender": Customer.gender,
            "city": Customer.city,
            "country": Customer.country,
            "industry": Customer.industry,
            "annual_income": Customer.annual_income,
            "source": Customer.source,
        }
        PROFILE_FIELDS = {
            "total_revenue": CustomerProfile.total_revenue,
            "lifetime_value": CustomerProfile.lifetime_value,
            "predicted_ltv": CustomerProfile.predicted_ltv,
            "rfm_score": CustomerProfile.rfm_score,
            "rfm_segment": CustomerProfile.rfm_segment,
            "churn_score": CustomerProfile.churn_score,
            "churn_risk": CustomerProfile.churn_risk,
            "engagement_score": CustomerProfile.engagement_score,
            "email_open_rate": CustomerProfile.email_open_rate,
            "email_click_rate": CustomerProfile.email_click_rate,
            "purchase_frequency": CustomerProfile.purchase_frequency,
            "loyalty_tier": CustomerProfile.loyalty_tier,
            "sentiment_label": CustomerProfile.sentiment_label,
            "preferred_category": CustomerProfile.preferred_category,
            "recency_days": CustomerProfile.recency_days,
            "frequency": CustomerProfile.frequency,
            "monetary_value": CustomerProfile.monetary_value,
        }

        field = rule.field
        op = rule.operator
        val = rule.value
        val2 = rule.value2

        # Resolve column
        col = CUSTOMER_FIELDS.get(field) or PROFILE_FIELDS.get(field)
        if col is None:
            return None

        dtype = rule.data_type

        def cast(v):
            if dtype == "number":
                return float(v)
            elif dtype == "date":
                return datetime.fromisoformat(v)
            return v

        try:
            if op == "eq":
                return col == cast(val)
            elif op == "neq":
                return col != cast(val)
            elif op == "gt":
                return col > cast(val)
            elif op == "gte":
                return col >= cast(val)
            elif op == "lt":
                return col < cast(val)
            elif op == "lte":
                return col <= cast(val)
            elif op == "between":
                return and_(col >= cast(val), col <= cast(val2))
            elif op == "in":
                vals = [v.strip() for v in val.split(",")]
                return col.in_(vals)
            elif op == "contains":
                return col.ilike(f"%{val}%")
            else:
                return None
        except Exception:
            return None

    def _query_segment(self, segment: CustomerSegment, limit: Optional[int] = None):
        """Build and execute the segmentation query."""
        query = self.db.query(Customer).join(
            CustomerProfile, Customer.id == CustomerProfile.customer_id, isouter=True
        ).filter(Customer.is_duplicate == False, Customer.is_active == True)

        filters = []
        for rule in segment.rules:
            f = self._build_customer_filter(rule)
            if f is not None:
                filters.append(f)

        if filters:
            if segment.filter_logic == "OR":
                query = query.filter(or_(*filters))
            else:
                query = query.filter(and_(*filters))

        if limit:
            query = query.limit(limit)

        return query.all()

    def create_segment(self, payload: CustomerSegmentCreate) -> CustomerSegment:
        seg = CustomerSegment(
            name=payload.name,
            description=payload.description,
            filter_logic=payload.filter_logic,
            filters=[r.dict() for r in payload.rules],
        )
        self.db.add(seg)
        self.db.flush()

        for r in payload.rules:
            rule = SegmentRule(
                segment_id=seg.id,
                field=r.field, operator=r.operator,
                value=r.value, value2=r.value2,
                data_type=r.data_type,
            )
            self.db.add(rule)

        self.db.commit()
        self.db.refresh(seg)
        self.compute_segment_members(seg.id)
        return seg

    def update_segment(self, segment_id: int, payload: CustomerSegmentUpdate) -> CustomerSegment:
        seg = self.db.query(CustomerSegment).filter(CustomerSegment.id == segment_id).first()
        if not seg:
            raise HTTPException(status_code=404, detail="Segment not found")

        if payload.name is not None:
            seg.name = payload.name
        if payload.description is not None:
            seg.description = payload.description
        if payload.filter_logic is not None:
            seg.filter_logic = payload.filter_logic

        if payload.rules is not None:
            # Delete old rules
            self.db.query(SegmentRule).filter(SegmentRule.segment_id == segment_id).delete()
            for r in payload.rules:
                rule = SegmentRule(
                    segment_id=seg.id,
                    field=r.field, operator=r.operator,
                    value=r.value, value2=r.value2,
                    data_type=r.data_type,
                )
                self.db.add(rule)

        self.db.commit()
        self.db.refresh(seg)
        self.compute_segment_members(seg.id)
        return seg

    def compute_segment_members(self, segment_id: int) -> int:
        """Run the segment query and store matching customer IDs."""
        seg = self.db.query(CustomerSegment).filter(CustomerSegment.id == segment_id).first()
        if not seg:
            return 0

        customers = self._query_segment(seg)

        # Clear existing members
        self.db.query(SegmentCustomer).filter(SegmentCustomer.segment_id == segment_id).delete()
        self.db.commit()

        for c in customers:
            sc = SegmentCustomer(segment_id=segment_id, customer_id=c.id)
            self.db.add(sc)

        seg.customer_count = len(customers)
        seg.last_computed_at = datetime.utcnow()
        self.db.commit()
        return len(customers)

    def preview_segment(self, segment_id: int, limit: int = 20) -> List[dict]:
        seg = self.db.query(CustomerSegment).filter(CustomerSegment.id == segment_id).first()
        if not seg:
            raise HTTPException(status_code=404, detail="Segment not found")

        customers = self._query_segment(seg, limit=limit)
        result = []
        for c in customers:
            profile = self.db.query(CustomerProfile).filter(
                CustomerProfile.customer_id == c.id
            ).first()
            result.append({
                "id": c.id,
                "name": f"{c.first_name} {c.last_name}",
                "email": c.email,
                "city": c.city,
                "country": c.country,
                "total_revenue": profile.total_revenue if profile else 0,
                "churn_risk": profile.churn_risk if profile else None,
                "engagement_score": profile.engagement_score if profile else 0,
                "loyalty_tier": profile.loyalty_tier if profile else None,
            })
        return result
