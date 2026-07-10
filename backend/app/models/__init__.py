from app.models.customer import Customer, CustomerIdentity, CustomerProfile
from app.models.product import Product
from app.models.transaction import Transaction
from app.models.event import WebsiteEvent
from app.models.review import CustomerReview
from app.models.email import EmailEngagement, EmailTemplate, EmailLog, EmailAnalytics
from app.models.segment import CustomerSegment, SegmentRule, SegmentCustomer
from app.models.ml import MLModel, MLPrediction, Recommendation
from app.models.log import ProcessingLog

__all__ = [
    "Customer", "CustomerIdentity", "CustomerProfile",
    "Product",
    "Transaction",
    "WebsiteEvent",
    "CustomerReview",
    "EmailEngagement", "EmailTemplate", "EmailLog", "EmailAnalytics",
    "CustomerSegment", "SegmentRule", "SegmentCustomer",
    "MLModel", "MLPrediction", "Recommendation",
    "ProcessingLog",
]
