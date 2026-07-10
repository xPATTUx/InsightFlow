"""
Enterprise Data Generator Service
Generates realistic synthetic data for all ICIP tables using Faker.
No file uploads — all data created in-memory and persisted to DB.
"""
import random
import uuid
from datetime import datetime, timedelta
from typing import List
import numpy as np
from faker import Faker
from sqlalchemy.orm import Session

from app.models.customer import Customer, CustomerIdentity
from app.models.product import Product
from app.models.transaction import Transaction
from app.models.event import WebsiteEvent
from app.models.review import CustomerReview
from app.models.email import EmailEngagement
from app.models.log import ProcessingLog

fake = Faker()
Faker.seed(42)
random.seed(42)
np.random.seed(42)

CATEGORIES = [
    "Electronics", "Clothing", "Home & Garden", "Sports", "Beauty",
    "Books", "Toys", "Automotive", "Food & Beverage", "Health",
]
BRANDS = {
    "Electronics": ["TechPro", "NovaTech", "EliteGear", "SmartCore", "PixelMax"],
    "Clothing": ["UrbanStyle", "FashionX", "LuxWear", "ActiveFit", "TrendSet"],
    "Home & Garden": ["HomeEssentials", "GardenPro", "CozyNest", "UrbanGreen", "HomeDecor"],
    "Sports": ["SportElite", "ProActive", "FitZone", "AthleticX", "PeakPerform"],
    "Beauty": ["GlowUp", "PureBeauty", "LuxSkin", "VelvetTouch", "NaturGlow"],
    "Books": ["KnowledgeHub", "PageTurner", "MindExpand", "StoryWorld", "EduPress"],
    "Toys": ["PlayWorld", "FunZone", "KidsJoy", "ToyMaster", "GameSphere"],
    "Automotive": ["AutoPro", "DriveElite", "CarTech", "SpeedMax", "RoadMaster"],
    "Food & Beverage": ["FreshFarm", "OrganicBite", "TasteMakers", "PureNature", "FoodCraft"],
    "Health": ["HealthPlus", "WellnessCore", "VitaBoost", "PureHealth", "MedSupply"],
}
CHANNELS = ["web", "mobile", "store", "phone"]
PAYMENT_METHODS = ["credit_card", "debit_card", "paypal", "bank_transfer", "apple_pay"]
SOURCES = ["web_signup", "mobile_app", "crm_import", "pos_system", "referral", "social_media"]
COUNTRIES = ["United States", "United Kingdom", "Canada", "Australia", "Germany",
             "France", "Netherlands", "India", "Singapore", "Japan"]
INDUSTRIES = ["Technology", "Finance", "Healthcare", "Retail", "Manufacturing",
              "Education", "Real Estate", "Media", "Consulting", "Energy"]
DEVICES = ["desktop", "mobile", "tablet"]
BROWSERS = ["Chrome", "Safari", "Firefox", "Edge"]

EVENT_TYPES = ["page_view", "product_view", "add_to_cart", "purchase", "search", "wishlist"]
REVIEW_POSITIVES = [
    "Excellent product, highly recommend!", "Great quality, very satisfied.",
    "Exceeded my expectations. Worth every penny.", "Fast delivery and perfect condition.",
    "Amazing value for money. Will buy again.", "Superb build quality.",
]
REVIEW_NEUTRALS = [
    "Product is okay, does the job.", "Decent quality for the price.",
    "Met my expectations, nothing special.", "Average product, works as described.",
    "Good enough for everyday use.",
]
REVIEW_NEGATIVES = [
    "Disappointing quality, not as described.", "Poor packaging, arrived damaged.",
    "Would not recommend to others.", "Stopped working after a week.",
    "Very poor quality. Expected better.",
]
CHURN_SENTIMENTS = {
    "high": REVIEW_NEGATIVES,
    "medium": REVIEW_NEUTRALS,
    "low": REVIEW_POSITIVES,
}
LOYALTY_TIERS = {
    (0, 500): "Bronze",
    (500, 2000): "Silver",
    (2000, 5000): "Gold",
    (5000, float("inf")): "Platinum",
}


def _loyalty_tier(revenue: float) -> str:
    for (low, high), tier in LOYALTY_TIERS.items():
        if low <= revenue < high:
            return tier
    return "Bronze"


class DataGeneratorService:
    def __init__(self, db: Session):
        self.db = db

    def _log(self, operation: str, stage: str, status: str, message: str,
             records_in: int = 0, records_out: int = 0,
             details: dict = None, duration: float = None) -> ProcessingLog:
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

    def generate_all(self, customer_count: int = 500):
        import time
        start = time.time()
        self._log("generate_all", "data_generation", "running",
                  f"Starting full enterprise dataset generation for {customer_count} customers")

        # Wipe existing generated data (keep templates)
        from app.models.ml import MLPrediction, Recommendation
        from app.models.segment import SegmentCustomer, SegmentRule, CustomerSegment
        from app.models.email import EmailLog, EmailAnalytics
        from app.models.customer import CustomerProfile
        for model in [MLPrediction, Recommendation, SegmentCustomer, SegmentRule,
                      CustomerSegment, EmailLog, EmailAnalytics,
                      EmailEngagement, CustomerReview, WebsiteEvent,
                      Transaction, CustomerProfile, CustomerIdentity, Customer, Product]:
            self.db.query(model).delete()
        self.db.commit()

        products = self._generate_products()
        customers = self._generate_customers(customer_count)
        self._generate_transactions(customers, products)
        self._generate_website_events(customers, products)
        self._generate_reviews(customers, products)
        self._generate_email_engagement_history(customers)

        duration = time.time() - start
        self._log("generate_all", "data_generation", "completed",
                  f"Dataset generation complete in {duration:.1f}s",
                  records_in=customer_count,
                  records_out=self.db.query(Customer).count(),
                  duration=duration)

    def _generate_products(self, count: int = 200) -> List[Product]:
        products = []
        for i in range(count):
            category = random.choice(CATEGORIES)
            brand = random.choice(BRANDS[category])
            sub_cats = {
                "Electronics": ["Smartphones", "Laptops", "Audio", "Cameras", "Wearables"],
                "Clothing": ["Men", "Women", "Kids", "Accessories", "Footwear"],
                "Home & Garden": ["Furniture", "Kitchen", "Bedding", "Outdoor", "Lighting"],
                "Sports": ["Fitness", "Outdoor", "Team Sports", "Water Sports", "Cycling"],
                "Beauty": ["Skincare", "Makeup", "Haircare", "Fragrance", "Body Care"],
                "Books": ["Fiction", "Non-Fiction", "Technical", "Children", "Academic"],
                "Toys": ["Action Figures", "Board Games", "Educational", "Outdoor", "Puzzles"],
                "Automotive": ["Parts", "Accessories", "Tools", "Electronics", "Cleaning"],
                "Food & Beverage": ["Snacks", "Beverages", "Organic", "Supplements", "Gourmet"],
                "Health": ["Vitamins", "Equipment", "Personal Care", "Medical", "Wellness"],
            }
            sub_cat = random.choice(sub_cats.get(category, ["General"]))
            price = round(random.uniform(9.99, 999.99), 2)
            cost = round(price * random.uniform(0.3, 0.6), 2)
            adj = random.choice(["Pro", "Elite", "Max", "Plus", "Ultra", "Smart", "Active"])
            noun = fake.word().capitalize()
            p = Product(
                sku=f"SKU-{str(uuid.uuid4())[:8].upper()}",
                name=f"{brand} {adj} {noun} {i+1}",
                description=fake.sentence(nb_words=20),
                category=category, sub_category=sub_cat, brand=brand,
                price=price, cost=cost,
                margin=round((price - cost) / price * 100, 2),
                stock_quantity=random.randint(0, 500),
                image_url=f"https://picsum.photos/seed/{i+1}/400/300",
                tags=[category.lower(), brand.lower(), sub_cat.lower()],
                rating=round(random.uniform(2.5, 5.0), 1),
                review_count=random.randint(0, 500),
                is_active=random.random() > 0.05,
            )
            products.append(p)
        self.db.bulk_save_objects(products)
        self.db.commit()
        products = self.db.query(Product).all()
        self._log("generate_products", "data_generation", "completed",
                  f"Generated {len(products)} products", records_out=len(products))
        return products

    def _generate_customers(self, count: int) -> List[Customer]:
        # Create a small batch of intentional near-duplicates for identity resolution demo
        customers = []
        duplicate_count = max(10, count // 20)  # ~5% duplicates
        base_date = datetime.utcnow() - timedelta(days=730)

        for i in range(count):
            country = random.choice(COUNTRIES)
            dob = fake.date_of_birth(minimum_age=18, maximum_age=70)
            age = (datetime.today().date() - dob).days // 365
            gender = random.choice(["male", "female", "other"])
            # Skew income by industry
            industry = random.choice(INDUSTRIES)
            income_base = {"Technology": 120000, "Finance": 150000, "Healthcare": 100000,
                           "Retail": 65000, "Manufacturing": 75000, "Education": 60000,
                           "Real Estate": 90000, "Media": 80000, "Consulting": 130000,
                           "Energy": 95000}.get(industry, 80000)
            annual_income = round(income_base * random.uniform(0.5, 2.0), 2)

            # Spread created_at over 2 years for growth charts
            days_ago = random.randint(0, 730)
            created_at = datetime.utcnow() - timedelta(days=days_ago)

            c = Customer(
                external_id=f"CUST-{str(uuid.uuid4())[:8].upper()}",
                first_name=fake.first_name(),
                last_name=fake.last_name(),
                email=fake.unique.email(),
                phone=fake.phone_number(),
                date_of_birth=datetime.combine(dob, datetime.min.time()),
                gender=gender,
                age=age,
                address_line1=fake.street_address(),
                city=fake.city(),
                state=fake.state(),
                country=country,
                zip_code=fake.postcode(),
                company=fake.company(),
                job_title=fake.job(),
                industry=industry,
                annual_income=annual_income,
                source=random.choice(SOURCES),
                is_active=random.random() > 0.05,
                is_duplicate=False,
                created_at=created_at,
            )
            customers.append(c)

        self.db.bulk_save_objects(customers)
        self.db.commit()

        # Add duplicates
        real_customers = self.db.query(Customer).limit(duplicate_count).all()
        dupes = []
        for orig in real_customers:
            d = Customer(
                external_id=f"DUP-{str(uuid.uuid4())[:8].upper()}",
                first_name=orig.first_name,
                last_name=orig.last_name,
                email=f"dup.{orig.email}",
                phone=orig.phone,
                date_of_birth=orig.date_of_birth,
                gender=orig.gender, age=orig.age,
                address_line1=orig.address_line1,
                city=orig.city, state=orig.state,
                country=orig.country, zip_code=orig.zip_code,
                company=orig.company, job_title=orig.job_title,
                industry=orig.industry, annual_income=orig.annual_income,
                source=random.choice(SOURCES),
                is_active=False, is_duplicate=True,
                created_at=orig.created_at + timedelta(hours=random.randint(1, 48)),
            )
            dupes.append(d)
        self.db.bulk_save_objects(dupes)
        self.db.commit()

        all_customers = self.db.query(Customer).filter(Customer.is_duplicate == False).all()

        # Generate identities for each customer
        identities = []
        for c in all_customers:
            identities.append(CustomerIdentity(
                customer_id=c.id, identity_type="email",
                identity_value=c.email, source=c.source,
                confidence_score=1.0, is_primary=True,
                resolved_at=c.created_at,
            ))
            if c.phone:
                identities.append(CustomerIdentity(
                    customer_id=c.id, identity_type="phone",
                    identity_value=c.phone, source=c.source,
                    confidence_score=0.9, is_primary=False,
                    resolved_at=c.created_at,
                ))
            if random.random() > 0.4:
                identities.append(CustomerIdentity(
                    customer_id=c.id, identity_type="cookie_id",
                    identity_value=str(uuid.uuid4()), source="web",
                    confidence_score=0.7, is_primary=False,
                ))
        self.db.bulk_save_objects(identities)
        self.db.commit()

        self._log("generate_customers", "data_generation", "completed",
                  f"Generated {len(all_customers)} customers + {duplicate_count} duplicates",
                  records_out=len(all_customers) + duplicate_count)
        return all_customers

    def _generate_transactions(self, customers: List[Customer], products: List[Product]):
        """Generate realistic transaction history with purchase frequency patterns."""
        transactions = []
        # Segment customers into purchase frequency tiers
        high_buyers = customers[:len(customers) // 5]      # top 20% → heavy buyers
        mid_buyers = customers[len(customers) // 5: len(customers) // 2]
        low_buyers = customers[len(customers) // 2:]

        def make_txns(custs, min_t, max_t):
            for c in custs:
                n = random.randint(min_t, max_t)
                # Determine preferred category
                pref_cat = random.choice(CATEGORIES)
                for _ in range(n):
                    # 60% chance of buying from preferred category
                    if random.random() < 0.6:
                        cat_products = [p for p in products if p.category == pref_cat]
                        prod = random.choice(cat_products) if cat_products else random.choice(products)
                    else:
                        prod = random.choice(products)
                    qty = random.randint(1, 4)
                    discount = round(prod.price * random.choice([0, 0, 0, 0.05, 0.1, 0.15, 0.2]), 2)
                    unit_price = round(prod.price - discount, 2)
                    total = round(unit_price * qty, 2)
                    tax = round(total * 0.08, 2)
                    # Spread over last 2 years, more recent for active customers
                    days_ago = random.randint(1, 730)
                    txn_date = datetime.utcnow() - timedelta(days=days_ago)
                    t = Transaction(
                        transaction_id=f"TXN-{str(uuid.uuid4())[:12].upper()}",
                        customer_id=c.id, product_id=prod.id,
                        quantity=qty, unit_price=unit_price,
                        total_amount=total, discount_amount=discount,
                        tax_amount=tax, net_amount=total + tax,
                        currency="USD",
                        payment_method=random.choice(PAYMENT_METHODS),
                        channel=random.choice(CHANNELS),
                        status=random.choices(
                            ["completed", "completed", "completed", "refunded", "cancelled"],
                            weights=[80, 80, 80, 10, 5]
                        )[0],
                        shipping_city=c.city, shipping_country=c.country,
                        coupon_code=f"SAVE{random.randint(5,20)}" if discount > 0 else None,
                        source=c.source,
                        transaction_date=txn_date,
                    )
                    transactions.append(t)

        make_txns(high_buyers, 15, 40)
        make_txns(mid_buyers, 5, 14)
        make_txns(low_buyers, 1, 4)

        # Batch insert in chunks
        chunk = 500
        for i in range(0, len(transactions), chunk):
            self.db.bulk_save_objects(transactions[i:i+chunk])
            self.db.commit()

        total = self.db.query(Transaction).count()
        self._log("generate_transactions", "data_generation", "completed",
                  f"Generated {total} transactions", records_out=total)

    def _generate_website_events(self, customers: List[Customer], products: List[Product]):
        """Generate website browsing event stream."""
        events = []
        pages = [
            ("/home", "Home Page"), ("/products", "Products"),
            ("/about", "About Us"), ("/cart", "Shopping Cart"),
            ("/checkout", "Checkout"), ("/account", "My Account"),
            ("/blog", "Blog"), ("/deals", "Today's Deals"),
        ]
        for c in customers:
            n_sessions = random.randint(2, 20)
            for s in range(n_sessions):
                session_id = str(uuid.uuid4())
                session_days_ago = random.randint(1, 365)
                session_start = datetime.utcnow() - timedelta(days=session_days_ago)
                n_events = random.randint(2, 12)
                for k in range(n_events):
                    etype = random.choices(
                        EVENT_TYPES, weights=[30, 25, 15, 5, 15, 10]
                    )[0]
                    prod = random.choice(products) if etype in ("product_view", "add_to_cart") else None
                    page_url, page_title = random.choice(pages)
                    if prod:
                        page_url = f"/product/{prod.id}"
                        page_title = prod.name
                    e = WebsiteEvent(
                        event_id=str(uuid.uuid4()),
                        customer_id=c.id,
                        session_id=session_id,
                        event_type=etype,
                        page_url=page_url,
                        page_title=page_title,
                        product_id=prod.id if prod else None,
                        category=prod.category if prod else None,
                        search_query=fake.word() if etype == "search" else None,
                        device_type=random.choice(DEVICES),
                        browser=random.choice(BROWSERS),
                        os=random.choice(["Windows", "macOS", "iOS", "Android"]),
                        ip_address=fake.ipv4(),
                        country=c.country, city=c.city,
                        session_duration=round(random.uniform(30, 1800), 1),
                        page_depth=k + 1,
                        is_bounce=(n_events == 1),
                        utm_source=random.choice(["google", "facebook", "email", "direct", None]),
                        utm_medium=random.choice(["cpc", "organic", "email", "social", None]),
                        utm_campaign=fake.slug() if random.random() > 0.6 else None,
                        event_timestamp=session_start + timedelta(minutes=k * random.randint(1, 10)),
                    )
                    events.append(e)

        chunk = 500
        for i in range(0, len(events), chunk):
            self.db.bulk_save_objects(events[i:i+chunk])
            self.db.commit()

        total = self.db.query(WebsiteEvent).count()
        self._log("generate_events", "data_generation", "completed",
                  f"Generated {total} website events", records_out=total)

    def _generate_reviews(self, customers: List[Customer], products: List[Product]):
        """Generate product reviews with sentiment."""
        reviews = []
        # Only customers who have transactions can review
        txn_customers = self.db.query(Transaction.customer_id, Transaction.product_id).distinct().limit(2000).all()
        pairs = list({(r.customer_id, r.product_id) for r in txn_customers})
        random.shuffle(pairs)
        # ~50% of purchasers leave a review
        pairs = pairs[:len(pairs) // 2]

        for customer_id, product_id in pairs:
            if random.random() > 0.7:  # 70% review rate
                continue
            rating = random.choices([1, 2, 3, 4, 5], weights=[5, 8, 15, 35, 37])[0]
            if rating >= 4:
                text = random.choice(REVIEW_POSITIVES) + " " + fake.sentence()
                sentiment_score = round(random.uniform(0.4, 1.0), 3)
                sentiment_label = "positive"
            elif rating == 3:
                text = random.choice(REVIEW_NEUTRALS) + " " + fake.sentence()
                sentiment_score = round(random.uniform(-0.2, 0.3), 3)
                sentiment_label = "neutral"
            else:
                text = random.choice(REVIEW_NEGATIVES) + " " + fake.sentence()
                sentiment_score = round(random.uniform(-1.0, -0.2), 3)
                sentiment_label = "negative"

            r = CustomerReview(
                customer_id=customer_id,
                product_id=product_id,
                rating=rating,
                title=fake.sentence(nb_words=6)[:-1],
                review_text=text,
                sentiment_score=sentiment_score,
                sentiment_label=sentiment_label,
                is_verified=random.random() > 0.15,
                helpful_votes=random.randint(0, 50),
                review_date=datetime.utcnow() - timedelta(days=random.randint(1, 600)),
            )
            reviews.append(r)

        chunk = 500
        for i in range(0, len(reviews), chunk):
            self.db.bulk_save_objects(reviews[i:i+chunk])
            self.db.commit()

        total = self.db.query(CustomerReview).count()
        self._log("generate_reviews", "data_generation", "completed",
                  f"Generated {total} reviews", records_out=total)

    def _generate_email_engagement_history(self, customers: List[Customer]):
        """Generate historical email engagement records (pre-existing campaigns)."""
        engagements = []
        template_types = ["recommendation", "retention", "loyalty"]
        campaign_subjects = {
            "recommendation": [
                "Products You'll Love This Week",
                "Hand-Picked Recommendations Just for You",
                "Based on Your Recent Activity",
            ],
            "retention": [
                "We Miss You! Here's 20% Off",
                "Come Back — Special Offer Inside",
                "Your Exclusive Re-Engagement Offer",
            ],
            "loyalty": [
                "Thank You! Your Loyalty Rewards Are Here",
                "You've Earned Platinum Status",
                "Exclusive Member Benefits Inside",
            ],
        }

        for c in customers:
            n_campaigns = random.randint(1, 8)
            for _ in range(n_campaigns):
                ttype = random.choice(template_types)
                subject = random.choice(campaign_subjects[ttype])
                sent_at = datetime.utcnow() - timedelta(days=random.randint(1, 365))
                is_delivered = random.random() > 0.05
                is_opened = is_delivered and random.random() > 0.55
                is_clicked = is_opened and random.random() > 0.6
                is_converted = is_clicked and random.random() > 0.7
                is_bounced = not is_delivered and random.random() > 0.5
                is_unsubscribed = is_opened and random.random() > 0.97
                revenue = round(random.uniform(20, 300), 2) if is_converted else 0.0

                e = EmailEngagement(
                    customer_id=c.id,
                    campaign_id=f"CAMP-{str(uuid.uuid4())[:8].upper()}",
                    subject=subject,
                    template_type=ttype,
                    sent_at=sent_at,
                    delivered_at=sent_at + timedelta(minutes=1) if is_delivered else None,
                    opened_at=sent_at + timedelta(hours=random.randint(1, 48)) if is_opened else None,
                    clicked_at=sent_at + timedelta(hours=random.randint(2, 72)) if is_clicked else None,
                    converted_at=sent_at + timedelta(hours=random.randint(3, 96)) if is_converted else None,
                    bounced_at=sent_at + timedelta(hours=1) if is_bounced else None,
                    unsubscribed_at=sent_at + timedelta(days=random.randint(1, 7)) if is_unsubscribed else None,
                    is_delivered=is_delivered, is_opened=is_opened,
                    is_clicked=is_clicked, is_converted=is_converted,
                    is_bounced=is_bounced, is_unsubscribed=is_unsubscribed,
                    revenue_attributed=revenue,
                )
                engagements.append(e)

        chunk = 500
        for i in range(0, len(engagements), chunk):
            self.db.bulk_save_objects(engagements[i:i+chunk])
            self.db.commit()

        total = self.db.query(EmailEngagement).count()
        self._log("generate_email_engagement", "data_generation", "completed",
                  f"Generated {total} historical email engagements", records_out=total)
