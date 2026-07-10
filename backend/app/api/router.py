from fastapi import APIRouter
from app.api.endpoints import (
    dashboard,
    data,
    customers,
    segments,
    ml,
    email_studio,
    analytics,
)

api_router = APIRouter()

api_router.include_router(dashboard.router, prefix="/dashboard", tags=["Dashboard"])
api_router.include_router(data.router, prefix="/data", tags=["Data & Processing"])
api_router.include_router(customers.router, prefix="/customers", tags=["Customers"])
api_router.include_router(segments.router, prefix="/segments", tags=["Segmentation"])
api_router.include_router(ml.router, prefix="/ml", tags=["ML Intelligence"])
api_router.include_router(email_studio.router, prefix="/email", tags=["Email Studio"])
api_router.include_router(analytics.router, prefix="/analytics", tags=["Analytics"])
