from pydantic import BaseModel
from typing import List, Dict, Any, Optional


class DashboardKPIs(BaseModel):
    total_customers: int
    total_revenue: float
    unified_profiles: int
    active_segments: int
    emails_sent: int
    avg_ltv: float
    avg_engagement_score: float
    high_churn_customers: int
    total_transactions: int
    avg_order_value: float
    total_products: int
    data_processed: bool


class ChartDataPoint(BaseModel):
    label: str
    value: float
    value2: Optional[float] = None


class DashboardCharts(BaseModel):
    customer_growth: List[ChartDataPoint]
    revenue_trend: List[ChartDataPoint]
    segment_distribution: List[ChartDataPoint]
    churn_distribution: List[ChartDataPoint]
    email_performance: List[ChartDataPoint]
    top_categories: List[ChartDataPoint]
    channel_distribution: List[ChartDataPoint]
