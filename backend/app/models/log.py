from sqlalchemy import Column, Integer, String, Float, DateTime, Text, JSON
from sqlalchemy.sql import func
from app.db.base import Base


class ProcessingLog(Base):
    __tablename__ = "processing_logs"

    id = Column(Integer, primary_key=True, index=True)
    operation = Column(String(100), nullable=False, index=True)
    stage = Column(String(100))  # data_generation, processing, segmentation, ml, email
    status = Column(String(50), default="running")  # running, completed, failed
    message = Column(Text)
    details = Column(JSON)
    records_input = Column(Integer)
    records_output = Column(Integer)
    records_failed = Column(Integer, default=0)
    duration_seconds = Column(Float)
    started_at = Column(DateTime, server_default=func.now())
    completed_at = Column(DateTime)
    created_at = Column(DateTime, server_default=func.now())
