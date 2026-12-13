from datetime import datetime, timezone
from sqlalchemy import Boolean, Column, DateTime, Float, ForeignKey, Integer, JSON, String, Text
from sqlalchemy.orm import relationship
from app.database import Base


def utcnow():
    return datetime.now(timezone.utc)


class DetectionRecord(Base):
    __tablename__ = "detection_records"

    id = Column(Integer, primary_key=True, index=True)
    analysis_uid = Column(String(48), unique=True, nullable=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=True, index=True)
    job_id = Column(String(64), unique=True, nullable=True, index=True)
    modality = Column(String(20), nullable=False, index=True)  # url | text | image | video | audio | qr
    status = Column(String(24), default="completed", nullable=False, index=True)
    progress_percent = Column(Integer, default=100, nullable=False)
    progress_stage = Column(String(120), default="Completed", nullable=False)

    # Privacy-conscious summary (no raw uploaded media stored by default)
    input_summary = Column(String(500), nullable=False)

    # Dual independent risk assessments
    risk_level = Column(String(24), nullable=False, index=True)  # Fraud risk alias for backward compatibility
    fraud_risk_level = Column(String(24), nullable=True, index=True)  # Low Risk | Suspicious | High Risk | Inconclusive
    manipulation_risk_level = Column(String(32), nullable=True, index=True)  # Low Risk | Suspicious | High Risk | Inconclusive | Not Applicable
    fraud_category = Column(String(100), nullable=False, index=True)

    # Strictly separated scores & model telemetry
    model_confidence = Column(Float, nullable=True)  # Fraud ML calibrated probability
    manipulation_model_confidence = Column(Float, nullable=True)  # Manipulation ML probability
    model_name = Column(String(160), nullable=True)
    model_version = Column(String(64), nullable=True)
    model_availability = Column(String(64), nullable=True)  # Ready | Rule-based fallback | Checkpoint missing | Partial
    rule_risk_score = Column(Float, nullable=True)
    media_manipulation_status = Column(String(48), nullable=True)
    processing_time_ms = Column(Float, nullable=True)
    limitations = Column(Text, nullable=True)

    # Provenance & audio metadata
    provenance_status = Column(String(48), nullable=True)  # Verified credentials | Invalid credentials | Credentials unavailable | Verification inconclusive
    provenance_json = Column(JSON, default=dict, nullable=False)
    audio_analysis_json = Column(JSON, default=dict, nullable=False)
    highlighted_phrases_json = Column(JSON, default=list, nullable=False)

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
    source_modality = Column(String(32), default="text", nullable=False)
    severity = Column(String(20), nullable=False)  # low | medium | high
    description = Column(Text, nullable=False)
    evidence = Column(String(500), nullable=True)
    model_or_rule = Column(String(120), nullable=True)
    confidence = Column(Float, nullable=True)
    bounding_box = Column(JSON, nullable=True)  # [x, y, w, h] for OCR image evidence
    timestamp_seconds = Column(Float, nullable=True)
    timestamp_end_seconds = Column(Float, nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    detection = relationship("DetectionRecord", back_populates="indicators")
