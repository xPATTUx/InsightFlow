"""
Data Processor Service
Handles:
- Data cleaning and validation
- Identity resolution (golden profile creation)
- RFM scoring
- Customer lifetime value calculation
- Engagement scoring
"""
import time
from datetime import datetime, timedelta
from typing import List, Dict, Tuple
from sqlalchemy.orm import Session
from sqlalchemy import func, and_

from app.models.customer import Customer, CustomerIdentity, CustomerProfile
from app.models.transaction import Transaction
from app.models.event import WebsiteEvent
from app.models.review import CustomerReview
from app.models.email import EmailEngagement
from app.models.log import ProcessingLog


class DataProcessorService:
    def __init__(self, db: Session):
        self.db = db

    def _log(self, operation: str, stage: str, status: str, message: str,
             records_in: int = 0, records_out: int = 0,
             details: dict = None, duration: float = None):
        log = ProcessingLog(
            operation=operation, stage=stage, status=status,
            message=message, records_input=records_in,
            records_output=records_out, details=details or {},
            duration_seconds=duration,
            completed_at=datetime.utcnow() if status in ("completed", "failed") else None,
        )
        self.db.add(log)
        self.db.commit()
        return log

    def run_full_pipeline(self):
        """Execute the complete data processing pipeline."""
        start = time.time()
        self._log("processing_pipeline", "processing", "running",
                  "Starting full data processing pipeline")

        self._clean_and_validate()
        self._resolve_identities()
        self._create_golden_profiles()
        self._calculate_rfm()
        self._calculate_ltv()
        self._calculate_engagement()

        duration = time.time() - start
        self._log("processing_pipeline", "processing", "completed",
                  f"Pipeline completed in {duration:.1f}s", duration=duration)

    def _clean_and_validate(self):
        """Data cleaning, deduplication, validation."""
        start = time.time()
        customers = self.db.query(Customer).all()
        cleaned = 0
        for c in customers:
            if c.email:
                c.email = c.email.strip().lower()
            if c.phone:
                c.phone = ''.join(filter(str.isdigit, c.phone))[:15]
            cleaned += 1
        self.db.commit()

        # Identify duplicates by email/phone similarity
        # Simple rule: mark customers with dup. prefix as duplicates
        duplicates = self.db.query(Customer).filter(Customer.email.like("dup.%")).all()
        for d in duplicates:
            d.is_duplicate = True
        self.db.commit()

        duration = time.time() - start
        self._log("clean_and_validate", "processing", "completed",
                  f"Cleaned {cleaned} customers, marked {len(duplicates)} duplicates",
                  records_in=len(customers), records_out=cleaned,
                  details={"duplicates": len(duplicates)}, duration=duration)

    def _resolve_identities(self):
        """Merge duplicate identities into primary customer records."""
        start = time.time()
        duplicates = self.db.query(Customer).filter(Customer.is_duplicate == True).all()
        resolved = 0

        for dup in duplicates:
            # Find primary by matching email pattern
            original_email = dup.email.replace("dup.", "")
            primary = self.db.query(Customer).filter(
                Customer.email == original_email,
                Customer.is_duplicate == False,
            ).first()
            if not primary:
                continue

            # Reassign identities to primary
            dup_identities = self.db.query(CustomerIdentity).filter(
                CustomerIdentity.customer_id == dup.id
            ).all()
            for ident in dup_identities:
                ident.customer_id = primary.id
                ident.is_primary = False
                ident.confidence_score = 0.8
            resolved += 1

        self.db.commit()
        duration = time.time() - start
        self._log("resolve_identities", "processing", "completed",
                  f"Resolved {resolved} duplicate identities",
                  records_in=len(duplicates), records_out=resolved, duration=duration)

    def _create_golden_profiles(self):
        """Create or update golden customer profiles for all non-duplicate customers."""
        start = time.time()
        customers = self.db.query(Customer).filter(Customer.is_duplicate == False).all()
        created = 0
        now = datetime.utcnow()

        for c in customers:
            existing = self.db.query(CustomerProfile).filter(
                CustomerProfile.customer_id == c.id
            ).first()

            # Fetch purchase data
            txns = self.db.query(Transaction).filter(
                Transaction.customer_id == c.id,
                Transaction.status == "completed",
            ).all()

            if txns:
                revenues = [t.total_amount for t in txns]
                total_rev = sum(revenues)
                aov = total_rev / len(txns)
                dates = sorted([t.transaction_date for t in txns])
                first_date = dates[0]
                last_date = dates[-1]
                recency = (now - last_date).days
                frequency = len(txns)
            else:
                total_rev = 0.0
                aov = 0.0
                first_date = None
                last_date = None
                recency = 999
                frequency = 0

            # Preferred category
            from sqlalchemy import func as sqlfunc
            from app.models.product import Product
            cat_query = self.db.query(
                Product.category, sqlfunc.count(Transaction.id).label("cnt")
            ).join(Transaction, Transaction.product_id == Product.id).filter(
                Transaction.customer_id == c.id
            ).group_by(Product.category).order_by(sqlfunc.count(Transaction.id).desc()).first()
            pref_cat = cat_query[0] if cat_query else None

            # Top products
            top_p = self.db.query(Transaction.product_id).filter(
                Transaction.customer_id == c.id
            ).group_by(Transaction.product_id).order_by(
                sqlfunc.count(Transaction.id).desc()
            ).limit(5).all()
            top_products = [r[0] for r in top_p]

            # Loyalty tier
            tier_map = [(0, 500, "Bronze"), (500, 2000, "Silver"),
                        (2000, 5000, "Gold"), (5000, float("inf"), "Platinum")]
            tier = "Bronze"
            for low, high, t in tier_map:
                if low <= total_rev < high:
                    tier = t
                    break

            loyalty_points = int(total_rev * 1.5)

            # Completeness
            fields = [c.phone, c.date_of_birth, c.address_line1,
                      c.company, c.job_title, c.industry, c.annual_income]
            completeness = round(sum(1 for f in fields if f is not None) / len(fields) * 100, 1)

            if existing:
                profile = existing
            else:
                profile = CustomerProfile(customer_id=c.id)
                self.db.add(profile)

            profile.total_revenue = round(total_rev, 2)
            profile.average_order_value = round(aov, 2)
            profile.lifetime_value = round(total_rev * 1.2, 2)  # Simple LTV estimate
            profile.purchase_frequency = round(frequency / max((now - c.created_at).days / 30, 1), 2)
            profile.frequency = frequency
            profile.monetary_value = round(total_rev, 2)
            profile.recency_days = recency
            profile.first_purchase_date = first_date
            profile.last_purchase_date = last_date
            profile.last_activity_date = last_date or c.created_at
            profile.preferred_category = pref_cat
            profile.top_products = top_products
            profile.loyalty_tier = tier
            profile.loyalty_points = loyalty_points
            profile.profile_completeness = completeness
            profile.is_golden = True
            profile.processed_at = now
            created += 1

        self.db.commit()
        duration = time.time() - start
        self._log("create_golden_profiles", "processing", "completed",
                  f"Created/updated {created} golden profiles",
                  records_in=len(customers), records_out=created, duration=duration)

    def _calculate_rfm(self):
        """Assign RFM scores and segments to all golden profiles."""
        start = time.time()
        profiles = self.db.query(CustomerProfile).filter(
            CustomerProfile.is_golden == True
        ).all()
        if not profiles:
            return

        recencies = [p.recency_days or 999 for p in profiles]
        frequencies = [p.frequency or 0 for p in profiles]
        monetaries = [p.monetary_value or 0 for p in profiles]

        def score_5(values, ascending=True):
            """Return 1-5 quintile scores."""
            sorted_vals = sorted(set(values))
            n = len(sorted_vals)
            if n == 0:
                return {v: 1 for v in values}
            quintile_size = max(1, n // 5)
            result = {}
            for val in values:
                rank = sorted_vals.index(val)
                q = min(5, rank // quintile_size + 1)
                result[val] = (6 - q) if ascending else q
            return result

        r_scores = score_5(recencies, ascending=True)   # low recency → high score
        f_scores = score_5(frequencies, ascending=False)
        m_scores = score_5(monetaries, ascending=False)

        def rfm_segment(r, f, m):
            score = r + f + m
            if r >= 4 and f >= 4 and m >= 4:
                return "Champions"
            elif r >= 3 and f >= 3:
                return "Loyal Customers"
            elif r >= 4 and f <= 2:
                return "Promising"
            elif r >= 3 and f <= 2 and m >= 3:
                return "Potential Loyalists"
            elif r <= 2 and f >= 3:
                return "At Risk"
            elif r <= 2 and f <= 2 and m >= 3:
                return "Can\'t Lose Them"
            elif r <= 2 and f <= 2 and m <= 2:
                return "Hibernating"
            elif r == 1:
                return "Lost"
            else:
                return "Need Attention"

        for p in profiles:
            r = r_scores.get(p.recency_days or 999, 1)
            f = f_scores.get(p.frequency or 0, 1)
            m = m_scores.get(p.monetary_value or 0, 1)
            p.rfm_score = round((r + f + m) / 3, 2)
            p.rfm_segment = rfm_segment(r, f, m)

        self.db.commit()
        duration = time.time() - start
        self._log("calculate_rfm", "processing", "completed",
                  f"RFM scored {len(profiles)} profiles",
                  records_in=len(profiles), records_out=len(profiles), duration=duration)

    def _calculate_ltv(self):
        """Calculate predicted LTV using average order value and purchase frequency."""
        start = time.time()
        profiles = self.db.query(CustomerProfile).filter(
            CustomerProfile.is_golden == True
        ).all()
        now = datetime.utcnow()

        for p in profiles:
            customer = self.db.query(Customer).filter(Customer.id == p.customer_id).first()
            if not customer:
                continue
            tenure_months = max(1, (now - customer.created_at).days / 30)
            monthly_revenue = p.total_revenue / tenure_months
            # Projected 24-month LTV
            churn_rate = 0.05  # assumed 5% monthly churn base
            avg_margin = 0.35
            p.predicted_ltv = round(monthly_revenue * avg_margin / churn_rate, 2)
            p.lifetime_value = round(p.total_revenue * (1 + avg_margin), 2)

        self.db.commit()
        duration = time.time() - start
        self._log("calculate_ltv", "processing", "completed",
                  f"LTV calculated for {len(profiles)} profiles", duration=duration)

    def _calculate_engagement(self):
        """Calculate engagement score based on email + web activity."""
        start = time.time()
        profiles = self.db.query(CustomerProfile).filter(
            CustomerProfile.is_golden == True
        ).all()

        for p in profiles:
            cid = p.customer_id
            # Email engagement
            eng = self.db.query(EmailEngagement).filter(
                EmailEngagement.customer_id == cid
            ).all()
            total_sent = len(eng)
            opens = sum(1 for e in eng if e.is_opened)
            clicks = sum(1 for e in eng if e.is_clicked)
            open_rate = opens / total_sent if total_sent > 0 else 0.0
            click_rate = clicks / total_sent if total_sent > 0 else 0.0

            # Web sessions
            sessions = self.db.query(WebsiteEvent.session_id).filter(
                WebsiteEvent.customer_id == cid
            ).distinct().count()

            # Sentiment from reviews
            reviews = self.db.query(CustomerReview).filter(
                CustomerReview.customer_id == cid
            ).all()
            avg_sentiment = sum(r.sentiment_score or 0 for r in reviews) / len(reviews) if reviews else 0.0

            # Composite engagement score (0-100)
            score = (
                open_rate * 30 +
                click_rate * 20 +
                min(sessions / 10, 1) * 20 +
                (avg_sentiment + 1) / 2 * 15 +
                min(p.frequency or 0, 20) / 20 * 15
            )

            p.engagement_score = round(score * 100, 2)  # scale 0-100
            p.email_open_rate = round(open_rate * 100, 2)
            p.email_click_rate = round(click_rate * 100, 2)
            p.website_sessions = sessions
            p.sentiment_score = round(avg_sentiment, 3)
            p.sentiment_label = (
                "positive" if avg_sentiment > 0.2 else
                "negative" if avg_sentiment < -0.1 else "neutral"
            )

        self.db.commit()
        duration = time.time() - start
        self._log("calculate_engagement", "processing", "completed",
                  f"Engagement scored {len(profiles)} profiles", duration=duration)
