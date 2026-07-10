from pydantic import BaseModel
from typing import Optional, Any
from datetime import datetime


class ProcessingLogOut(BaseModel):
    id: int
    operation: str
    stage: Optional[str]
    status: str
    message: Optional[str]
    details: Optional[Any]
    records_input: Optional[int]
    records_output: Optional[int]
    records_failed: int
    duration_seconds: Optional[float]
    started_at: datetime
    completed_at: Optional[datetime]

    class Config:
        from_attributes = True
