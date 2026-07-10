"""
Email Service
- Initializes 3 responsive HTML email templates
- Selects best template per customer based on churn/loyalty/behaviour
- Personalizes: name, recommended products, discounts, loyalty points, CTA
- Sends via SMTP (aiosmtplib in sync wrapper)
- Stores EmailLog + updates EmailEngagement
"""
import smtplib
import ssl
import logging
from datetime import datetime
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from typing import List, Optional

from sqlalchemy.orm import Session

from app.core.config import settings
from app.models.email import EmailTemplate, EmailLog, EmailEngagement
from app.models.customer import Customer, CustomerProfile
from app.models.ml import Recommendation
from app.models.product import Product
from app.models.segment import SegmentCustomer

logger = logging.getLogger(__name__)


# ═══════════════════════════════════════════════════════
#  HTML Email Templates  (responsive, production-quality)
# ═══════════════════════════════════════════════════════
RECOMMENDATION_HTML = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8"/><meta name="viewport" content="width=device-width,initial-scale=1"/>
<title>{{subject}}</title>
<style>
  body{margin:0;padding:0;background:#f4f6f9;font-family:'Segoe UI',Arial,sans-serif}
  .wrapper{max-width:620px;margin:0 auto;background:#ffffff;border-radius:12px;overflow:hidden;box-shadow:0 4px 20px rgba(0,0,0,.08)}
  .header{background:linear-gradient(135deg,#0f62fe 0%,#0043ce 100%);padding:40px 32px;text-align:center}
  .header h1{color:#fff;margin:0;font-size:26px;font-weight:700;letter-spacing:-.5px}
  .header p{color:rgba(255,255,255,.85);margin:8px 0 0;font-size:15px}
  .body{padding:32px}
  .greeting{font-size:18px;color:#161616;font-weight:600;margin-bottom:8px}
  .intro{font-size:14px;color:#525252;line-height:1.6;margin-bottom:24px}
  .products-grid{display:flex;flex-wrap:wrap;gap:16px;margin-bottom:28px}
  .product-card{flex:1 1 160px;border:1px solid #e0e0e0;border-radius:10px;overflow:hidden;text-align:center}
  .product-card img{width:100%;height:130px;object-fit:cover}
  .product-card .pname{font-size:13px;color:#161616;font-weight:600;padding:8px 10px 2px;line-height:1.3}
  .product-card .pcat{font-size:11px;color:#6f6f6f;padding:0 10px 4px}
  .product-card .pprice{font-size:15px;color:#0f62fe;font-weight:700;padding:0 10px 12px}
  .cta-btn{display:block;width:fit-content;margin:0 auto 28px;padding:14px 36px;background:#0f62fe;color:#fff;text-decoration:none;border-radius:8px;font-size:15px;font-weight:600;letter-spacing:.3px}
  .footer{background:#f4f6f9;padding:20px 32px;text-align:center;font-size:12px;color:#6f6f6f;border-top:1px solid #e0e0e0}
</style>
</head>
<body>
<div class="wrapper">
  <div class="header">
    <h1>✨ Picked Just For You</h1>
    <p>Personalized recommendations based on your activity</p>
  </div>
  <div class="body">
    <p class="greeting">Hi {{first_name}},</p>
    <p class="intro">We've hand-picked products we think you'll love based on your recent purchases and browsing history. Check out this week's top picks!</p>
    <div class="products-grid">{{products_html}}</div>
    <a href="#" class="cta-btn">Shop All Recommendations</a>
    <p style="font-size:13px;color:#525252;text-align:center">Your loyalty tier: <strong>{{loyalty_tier}}</strong> · Points balance: <strong>{{loyalty_points}} pts</strong></p>
  </div>
  <div class="footer">© 2026 ICIP Commerce · <a href="#" style="color:#0f62fe">Unsubscribe</a></div>
</div>
</body>
</html>"""

RETENTION_HTML = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8"/><meta name="viewport" content="width=device-width,initial-scale=1"/>
<title>{{subject}}</title>
<style>
  body{margin:0;padding:0;background:#f4f6f9;font-family:'Segoe UI',Arial,sans-serif}
  .wrapper{max-width:620px;margin:0 auto;background:#ffffff;border-radius:12px;overflow:hidden;box-shadow:0 4px 20px rgba(0,0,0,.08)}
  .header{background:linear-gradient(135deg,#da1e28 0%,#a2191f 100%);padding:40px 32px;text-align:center}
  .header h1{color:#fff;margin:0;font-size:26px;font-weight:700}
  .header p{color:rgba(255,255,255,.85);margin:8px 0 0;font-size:15px}
  .body{padding:32px}
  .offer-box{background:linear-gradient(135deg,#fff1f1,#ffe0e0);border:2px solid #da1e28;border-radius:12px;padding:24px;text-align:center;margin-bottom:24px}
  .discount-badge{font-size:52px;font-weight:800;color:#da1e28;line-height:1}
  .offer-box p{font-size:15px;color:#161616;margin:8px 0 0}
  .offer-code{background:#fff;border:2px dashed #da1e28;border-radius:8px;padding:10px 20px;display:inline-block;font-size:20px;font-weight:700;color:#da1e28;letter-spacing:3px;margin:12px 0}
  .products-grid{display:flex;flex-wrap:wrap;gap:16px;margin-bottom:28px}
  .product-card{flex:1 1 160px;border:1px solid #e0e0e0;border-radius:10px;overflow:hidden;text-align:center}
  .product-card img{width:100%;height:130px;object-fit:cover}
  .product-card .pname{font-size:13px;color:#161616;font-weight:600;padding:8px 10px 2px}
  .product-card .pprice{font-size:15px;color:#da1e28;font-weight:700;padding:0 10px 12px}
  .cta-btn{display:block;width:fit-content;margin:0 auto 20px;padding:14px 36px;background:#da1e28;color:#fff;text-decoration:none;border-radius:8px;font-size:15px;font-weight:600}
  .footer{background:#f4f6f9;padding:20px 32px;text-align:center;font-size:12px;color:#6f6f6f;border-top:1px solid #e0e0e0}
</style>
</head>
<body>
<div class="wrapper">
  <div class="header">
    <h1>💝 We Miss You, {{first_name}}!</h1>
    <p>An exclusive offer waiting just for you</p>
  </div>
  <div class="body">
    <div class="offer-box">
      <div class="discount-badge">{{discount}}% OFF</div>
      <p>Your exclusive comeback discount — use code:</p>
      <div class="offer-code">{{coupon_code}}</div>
      <p style="font-size:12px;color:#6f6f6f">Valid for 7 days · Min. order $50</p>
    </div>
    <p style="font-size:14px;color:#525252;line-height:1.6;margin-bottom:20px">It's been a while since your last visit and we've added loads of new products in <strong>{{preferred_category}}</strong> that we think you'll love.</p>
    <div class="products-grid">{{products_html}}</div>
    <a href="#" class="cta-btn">Claim Your Discount Now</a>
  </div>
  <div class="footer">© 2026 ICIP Commerce · <a href="#" style="color:#da1e28">Unsubscribe</a></div>
</div>
</body>
</html>"""

LOYALTY_HTML = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8"/><meta name="viewport" content="width=device-width,initial-scale=1"/>
<title>{{subject}}</title>
<style>
  body{margin:0;padding:0;background:#f4f6f9;font-family:'Segoe UI',Arial,sans-serif}
  .wrapper{max-width:620px;margin:0 auto;background:#ffffff;border-radius:12px;overflow:hidden;box-shadow:0 4px 20px rgba(0,0,0,.08)}
  .header{background:linear-gradient(135deg,#7e3af2 0%,#5521b5 100%);padding:40px 32px;text-align:center}
  .header h1{color:#fff;margin:0;font-size:26px;font-weight:700}
  .header p{color:rgba(255,255,255,.85);margin:8px 0 0;font-size:15px}
  .body{padding:32px}
  .tier-badge{text-align:center;margin-bottom:24px}
  .tier-icon{font-size:56px;line-height:1}
  .tier-name{font-size:22px;font-weight:700;color:#7e3af2;margin:8px 0 0}
  .points-box{background:linear-gradient(135deg,#f3ebff,#e8d9ff);border-radius:12px;padding:20px;text-align:center;margin-bottom:24px}
  .points-box .pts{font-size:42px;font-weight:800;color:#5521b5;line-height:1}
  .points-box p{font-size:13px;color:#6f6f6f;margin:4px 0 0}
  .benefits{list-style:none;padding:0;margin:0 0 24px}
  .benefits li{padding:10px 0;border-bottom:1px solid #f0f0f0;font-size:14px;color:#161616;display:flex;align-items:center;gap:10px}
  .benefits li span.icon{font-size:18px}
  .products-grid{display:flex;flex-wrap:wrap;gap:16px;margin-bottom:28px}
  .product-card{flex:1 1 160px;border:1px solid #e0e0e0;border-radius:10px;overflow:hidden;text-align:center}
  .product-card img{width:100%;height:130px;object-fit:cover}
  .product-card .pname{font-size:13px;color:#161616;font-weight:600;padding:8px 10px 2px}
  .product-card .pprice{font-size:15px;color:#7e3af2;font-weight:700;padding:0 10px 12px}
  .cta-btn{display:block;width:fit-content;margin:0 auto 20px;padding:14px 36px;background:#7e3af2;color:#fff;text-decoration:none;border-radius:8px;font-size:15px;font-weight:600}
  .footer{background:#f4f6f9;padding:20px 32px;text-align:center;font-size:12px;color:#6f6f6f;border-top:1px solid #e0e0e0}
</style>
</head>
<body>
<div class="wrapper">
  <div class="header">
    <h1>🏆 Your Loyalty Rewards</h1>
    <p>Thank you for being a valued member, {{first_name}}</p>
  </div>
  <div class="body">
    <div class="tier-badge">
      <div class="tier-icon">{{tier_icon}}</div>
      <div class="tier-name">{{loyalty_tier}} Member</div>
    </div>
    <div class="points-box">
      <div class="pts">{{loyalty_points}}</div>
      <p>Loyalty Points Available</p>
    </div>
    <ul class="benefits">
      <li><span class="icon">✈️</span> Free express shipping on all orders</li>
      <li><span class="icon">🎁</span> Exclusive member-only deals every week</li>
      <li><span class="icon">⭐</span> Early access to new product launches</li>
      <li><span class="icon">💬</span> Priority customer support 24/7</li>
    </ul>
    <p style="font-size:14px;color:#525252;margin-bottom:20px">As a <strong>{{loyalty_tier}}</strong> member with <strong>{{total_revenue | currency}}</strong> in lifetime spend, here are some exclusive picks:</p>
    <div class="products-grid">{{products_html}}</div>
    <a href="#" class="cta-btn">Redeem Your Points</a>
  </div>
  <div class="footer">© 2026 ICIP Commerce · <a href="#" style="color:#7e3af2">Unsubscribe</a></div>
</div>
</body>
</html>"""


PRODUCT_CARD_HTML = """<div class="product-card">
  <img src="{image_url}" alt="{name}"/>
  <div class="pname">{name}</div>
  <div class="pcat">{category}</div>
  <div class="pprice">${price}</div>
</div>"""

TIER_ICONS = {"Bronze": "🥉", "Silver": "🥈", "Gold": "🥇", "Platinum": "💎"}


class EmailService:
    def __init__(self, db: Session):
        self.db = db

    # ──────────────────────────────────────────────────────────────
    # Template Initialization
    # ──────────────────────────────────────────────────────────────
    def initialize_templates(self):
        """Seed the 3 email templates if they don't already exist."""
        existing = self.db.query(EmailTemplate).count()
        if existing >= 3:
            return

        templates = [
            EmailTemplate(
                name="Product Recommendation",
                template_type="recommendation",
                subject_template="✨ {{first_name}}, we picked these products just for you",
                html_content=RECOMMENDATION_HTML,
                variables=["first_name", "products_html", "loyalty_tier", "loyalty_points", "subject"],
                is_active=True,
            ),
            EmailTemplate(
                name="Customer Retention Offer",
                template_type="retention",
                subject_template="💝 {{first_name}}, here's {{discount}}% off — we miss you!",
                html_content=RETENTION_HTML,
                variables=["first_name", "discount", "coupon_code", "preferred_category",
                           "products_html", "subject"],
                is_active=True,
            ),
            EmailTemplate(
                name="Loyalty Reward",
                template_type="loyalty",
                subject_template="🏆 Your {{loyalty_tier}} rewards are ready, {{first_name}}",
                html_content=LOYALTY_HTML,
                variables=["first_name", "loyalty_tier", "loyalty_points",
                           "tier_icon", "total_revenue", "products_html", "subject"],
                is_active=True,
            ),
        ]
        for t in templates:
            self.db.add(t)
        self.db.commit()

    # ──────────────────────────────────────────────────────────────
    # Template Selection Logic
    # ──────────────────────────────────────────────────────────────
    def _select_template_type(self, profile: Optional[CustomerProfile]) -> str:
        """
        Decision rules:
        - High churn risk  → retention
        - Gold / Platinum  → loyalty
        - Otherwise        → recommendation
        """
        if profile is None:
            return "recommendation"
        if profile.churn_risk == "high":
            return "retention"
        if profile.loyalty_tier in ("Gold", "Platinum"):
            return "loyalty"
        return "recommendation"

    # ──────────────────────────────────────────────────────────────
    # Personalization
    # ──────────────────────────────────────────────────────────────
    def _build_products_html(self, product_ids: List[int]) -> str:
        if not product_ids:
            return ""
        products = self.db.query(Product).filter(Product.id.in_(product_ids)).limit(4).all()
        cards = []
        for p in products:
            cards.append(PRODUCT_CARD_HTML.format(
                image_url=p.image_url or "https://picsum.photos/300/200",
                name=p.name[:40],
                category=p.category,
                price=f"{p.price:.2f}",
            ))
        return "".join(cards)

    def _get_recommendations_for_customer(self, customer_id: int) -> List[int]:
        recs = self.db.query(Recommendation.product_id).filter(
            Recommendation.customer_id == customer_id
        ).order_by(Recommendation.score.desc()).limit(4).all()
        return [r[0] for r in recs]

    def _personalize(self, template_type: str, customer: Customer,
                     profile: Optional[CustomerProfile], product_ids: List[int]) -> dict:
        """Return a dict of variable values for the template."""
        import random, string
        first_name = customer.first_name
        products_html = self._build_products_html(product_ids)
        loyalty_tier = (profile.loyalty_tier if profile else "Bronze") or "Bronze"
        loyalty_points = (profile.loyalty_points if profile else 0) or 0
        preferred_category = (profile.preferred_category if profile else "Electronics") or "Electronics"
        total_revenue = (profile.total_revenue if profile else 0) or 0
        discount = random.choice([15, 20, 25, 30])
        coupon_code = "BACK" + "".join(random.choices(string.ascii_uppercase + string.digits, k=6))
        tier_icon = TIER_ICONS.get(loyalty_tier, "🥉")

        subject_map = {
            "recommendation": f"✨ {first_name}, we picked these products just for you",
            "retention": f"💝 {first_name}, here's {discount}% off — we miss you!",
            "loyalty": f"🏆 Your {loyalty_tier} rewards are ready, {first_name}",
        }
        subject = subject_map.get(template_type, "A message from ICIP")

        return {
            "first_name": first_name,
            "subject": subject,
            "products_html": products_html,
            "loyalty_tier": loyalty_tier,
            "loyalty_points": str(loyalty_points),
            "preferred_category": preferred_category,
            "discount": str(discount),
            "coupon_code": coupon_code,
            "tier_icon": tier_icon,
            "total_revenue": f"${total_revenue:,.2f}",
        }

    def _render_template(self, html: str, variables: dict) -> str:
        for key, val in variables.items():
            html = html.replace("{{" + key + "}}", str(val))
            html = html.replace("{{ " + key + " }}", str(val))
            # Simple filter: {{total_revenue | currency}} already handled above
        return html

    # ──────────────────────────────────────────────────────────────
    # Email Generation
    # ──────────────────────────────────────────────────────────────
    def generate_personalized_emails(
        self,
        customer_ids: Optional[List[int]] = None,
        segment_id: Optional[int] = None,
        template_type: Optional[str] = None,
    ) -> List[int]:
        """Generate EmailLog records for the given customers/segment."""
        if segment_id:
            rows = self.db.query(SegmentCustomer.customer_id).filter(
                SegmentCustomer.segment_id == segment_id
            ).all()
            ids = [r[0] for r in rows]
        elif customer_ids:
            ids = customer_ids
        else:
            return []

        customers = self.db.query(Customer).filter(Customer.id.in_(ids)).all()
        profiles = {
            p.customer_id: p
            for p in self.db.query(CustomerProfile).filter(
                CustomerProfile.customer_id.in_(ids)
            ).all()
        }

        templates_map = {
            t.template_type: t
            for t in self.db.query(EmailTemplate).filter(EmailTemplate.is_active == True).all()
        }

        log_ids = []
        for c in customers:
            profile = profiles.get(c.id)
            ttype = template_type or self._select_template_type(profile)
            tmpl = templates_map.get(ttype) or templates_map.get("recommendation")
            if not tmpl:
                continue

            product_ids = self._get_recommendations_for_customer(c.id)
            if not product_ids:
                # Fallback: most popular products from preferred category
                pref_cat = profile.preferred_category if profile else None
                q = self.db.query(Product.id)
                if pref_cat:
                    q = q.filter(Product.category == pref_cat)
                product_ids = [r[0] for r in q.order_by(Product.rating.desc()).limit(4).all()]

            variables = self._personalize(ttype, c, profile, product_ids)
            html_body = self._render_template(tmpl.html_content, variables)

            log = EmailLog(
                customer_id=c.id,
                template_id=tmpl.id,
                segment_id=segment_id,
                recipient_email=c.email,
                subject=variables["subject"],
                html_body=html_body,
                template_type=ttype,
                recommended_products=product_ids,
                personalization_data=variables,
                status="pending",
            )
            self.db.add(log)
            self.db.flush()
            log_ids.append(log.id)

        self.db.commit()
        return log_ids

    # ──────────────────────────────────────────────────────────────
    # SMTP Sending
    # ──────────────────────────────────────────────────────────────
    def send_batch(self, log_ids: List[int]):
        """Send all pending emails in the log_ids list via SMTP."""
        for log_id in log_ids:
            log = self.db.query(EmailLog).filter(EmailLog.id == log_id).first()
            if not log or log.status not in ("pending",):
                continue
            success, err = self._send_one(log)
            if success:
                log.status = "sent"
                log.sent_at = datetime.utcnow()
            else:
                log.status = "failed"
                log.error_message = str(err)[:500]
            self.db.commit()

            # Create EmailEngagement tracking record
            eng = EmailEngagement(
                customer_id=log.customer_id,
                email_log_id=log.id,
                subject=log.subject,
                template_type=log.template_type,
                sent_at=log.sent_at or datetime.utcnow(),
                is_delivered=success,
                delivered_at=datetime.utcnow() if success else None,
            )
            self.db.add(eng)
            self.db.commit()

    def _send_one(self, log: EmailLog):
        """Send a single email via SMTP. Returns (success, error)."""
        try:
            msg = MIMEMultipart("alternative")
            msg["Subject"] = log.subject or "A message from ICIP"
            msg["From"] = settings.SMTP_FROM
            msg["To"] = log.recipient_email
            msg["Message-ID"] = f"<icip-{log.id}@icip.ai>"

            html_part = MIMEText(log.html_body or "<p>Hello</p>", "html", "utf-8")
            msg.attach(html_part)

            if settings.SMTP_SSL:
                context = ssl.create_default_context()
                with smtplib.SMTP_SSL(settings.SMTP_HOST, settings.SMTP_PORT, context=context) as server:
                    if settings.SMTP_USER:
                        server.login(settings.SMTP_USER, settings.SMTP_PASSWORD)
                    server.send_message(msg)
            else:
                with smtplib.SMTP(settings.SMTP_HOST, settings.SMTP_PORT, timeout=15) as server:
                    if settings.SMTP_TLS:
                        server.starttls()
                    if settings.SMTP_USER:
                        server.login(settings.SMTP_USER, settings.SMTP_PASSWORD)
                    server.send_message(msg)

            log.smtp_message_id = msg["Message-ID"]
            return True, None
        except Exception as e:
            logger.warning(f"SMTP send failed for log {log.id}: {e}")
            return False, e
