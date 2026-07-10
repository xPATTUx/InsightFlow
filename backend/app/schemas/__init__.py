from app.schemas.customer import (
    CustomerOut, CustomerListOut, CustomerProfileOut, CustomerDetailOut,
    CustomerIdentityOut
)
from app.schemas.product import ProductOut, ProductListOut
from app.schemas.transaction import TransactionOut, TransactionListOut
from app.schemas.event import WebsiteEventOut
from app.schemas.review import CustomerReviewOut
from app.schemas.email import (
    EmailTemplateOut, EmailLogOut, EmailAnalyticsOut,
    EmailCampaignRequest, EmailSendResponse
)
from app.schemas.segment import (
    CustomerSegmentOut, CustomerSegmentCreate, CustomerSegmentUpdate,
    SegmentRuleCreate, SegmentPreviewOut
)
from app.schemas.ml import (
    MLModelOut, MLPredictionOut, RecommendationOut, MLPipelineRequest
)
from app.schemas.log import ProcessingLogOut
from app.schemas.dashboard import DashboardKPIs, DashboardCharts

__all__ = [
    "CustomerOut", "CustomerListOut", "CustomerProfileOut", "CustomerDetailOut",
    "CustomerIdentityOut", "ProductOut", "ProductListOut",
    "TransactionOut", "TransactionListOut", "WebsiteEventOut",
    "CustomerReviewOut", "EmailTemplateOut", "EmailLogOut", "EmailAnalyticsOut",
    "EmailCampaignRequest", "EmailSendResponse",
    "CustomerSegmentOut", "CustomerSegmentCreate", "CustomerSegmentUpdate",
    "SegmentRuleCreate", "SegmentPreviewOut",
    "MLModelOut", "MLPredictionOut", "RecommendationOut", "MLPipelineRequest",
    "ProcessingLogOut", "DashboardKPIs", "DashboardCharts",
]
