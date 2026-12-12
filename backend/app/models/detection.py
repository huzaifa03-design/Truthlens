from datetime import datetime, timezone
from sqlalchemy import Boolean, Column, DateTime, Float, ForeignKey, Integer, JSON, String, Text
from sqlalchemy.orm import relationship
from app.database import Base


def utcnow():
    return datetime.now(timezone.utc)


class DetectionRecord(Base):
    __tablename__ = "detection_records"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=True, index=True)
    job_id = Column(String(64), unique=True, nullable=True, index=True)
    modality = Column(String(20), nullable=False, index=True)  # url | text | image | video | qr
    status = Column(String(24), default="completed", nullable=False, index=True)  # queued | processing | completed | failed
    progress_percent = Column(Integer, default=100, nullable=False)
    progress_stage = Column(String(120), default="Completed", nullable=False)

    # Privacy-conscious summary (no raw uploaded media stored by default)
    input_summary = Column(String(500), nullable=False)
    risk_level = Column(String(24), nullable=False, index=True)  # Low Risk | Suspicious | High Risk | Inconclusive
    fraud_category = Column(String(100), nullable=False, index=True)

    # Kept strictly separate per prompt specification
    model_confidence = Column(Float, nullable=True)
    model_name = Column(String(120), nullable=True)
    rule_risk_score = Column(Float, nullable=True)
    media_manipulation_status = Column(String(40), nullable=True)  # Low Likelihood | Potential Manipulation | Inconclusive | Not Applicable

    explanation = Column(Text, nullable=False)
    precautions = Column(JSON, default=list, nullable=False)
    legal_references = Column(JSON, default=list, nullable=False)
    recommended_tutorial_slug = Column(String(120), nullable=True)
    metadata_json = Column(JSON, default=dict, nullable=False)

    retention_consented = Column(Boolean, default=False, nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False, index=True)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)

    user = relationship("User", back_populates="detections")
    indicators = relationship("DetectionIndicator", back_populates="detection", cascade="all, delete-orphan")


class DetectionIndicator(Base):
    __tablename__ = "detection_indicators"

    id = Column(Integer, primary_key=True, index=True)
    detection_id = Column(Integer, ForeignKey("detection_records.id", ondelete="CASCADE"), nullable=False, index=True)
    indicator_type = Column(String(64), nullable=False, index=True)
    severity = Column(String(20), nullable=False)  # low | medium | high
    description = Column(Text, nullable=False)
    evidence = Column(String(500), nullable=True)
    timestamp_seconds = Column(Float, nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    detection = relationship("DetectionRecord", back_populates="indicators")
