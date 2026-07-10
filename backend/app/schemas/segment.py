from pydantic import BaseModel
from typing import Optional, List, Any
from datetime import datetime


class SegmentRuleCreate(BaseModel):
    field: str
    operator: str  # eq, neq, gt, gte, lt, lte, in, between, contains
    value: str
    value2: Optional[str] = None
    data_type: str = "string"


class CustomerSegmentCreate(BaseModel):
    name: str
    description: Optional[str] = None
    filter_logic: str = "AND"
    filters: Optional[List[dict]] = None
    rules: List[SegmentRuleCreate]


class CustomerSegmentUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    filter_logic: Optional[str] = None
    rules: Optional[List[SegmentRuleCreate]] = None


class SegmentRuleOut(BaseModel):
    id: int
    field: str
    operator: str
    value: str
    value2: Optional[str]
    data_type: str

    class Config:
        from_attributes = True


class CustomerSegmentOut(BaseModel):
    id: int
    name: str
    description: Optional[str]
    filter_logic: str
    customer_count: int
    is_active: bool
    last_computed_at: Optional[datetime]
    created_at: datetime
    rules: List[SegmentRuleOut]

    class Config:
        from_attributes = True


class SegmentPreviewOut(BaseModel):
    total: int
    customers: List[Any]
