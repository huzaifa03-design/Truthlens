from datetime import datetime, timezone
from sqlalchemy import Boolean, Column, DateTime, Float, ForeignKey, Integer, JSON, String, Text
from sqlalchemy.orm import relationship
from app.database import Base


def utcnow():
    return datetime.now(timezone.utc)


class ScamReport(Base):
    __tablename__ = "scam_reports"

    id = Column(Integer, primary_key=True, index=True)
    report_uid = Column(String(48), unique=True, nullable=False, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True)
    detection_record_id = Column(Integer, ForeignKey("detection_records.id", ondelete="SET NULL"), nullable=True, index=True)

    modality = Column(String(24), nullable=False, index=True)  # url | text | image | video | audio | qr
    scam_category = Column(String(100), nullable=False, index=True)
    description = Column(Text, nullable=False)
    masked_summary = Column(String(500), nullable=False)

    moderation_status = Column(String(32), default="pending_verification", nullable=False, index=True)  # pending_verification | verified | rejected | inconclusive
    consent_for_intel = Column(Boolean, default=False, nullable=False)
    is_demo_synthetic = Column(Boolean, default=False, nullable=False, index=True)

    extracted_domains = Column(JSON, default=list, nullable=False)
    masked_phones = Column(JSON, default=list, nullable=False)
    masked_upis = Column(JSON, default=list, nullable=False)
    perceptual_hash = Column(String(64), nullable=True, index=True)
    embedding_vector = Column(JSON, default=list, nullable=False)

    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False, index=True)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)

    fingerprints = relationship("MaskedEntityFingerprint", back_populates="report", cascade="all, delete-orphan")


class CampaignCluster(Base):
    __tablename__ = "campaign_clusters"

    id = Column(Integer, primary_key=True, index=True)
    cluster_uid = Column(String(48), unique=True, nullable=False, index=True)
    campaign_category = Column(String(100), nullable=False, index=True)
    title = Column(String(220), nullable=False)
    summary = Column(Text, nullable=False)
    modalities = Column(JSON, default=list, nullable=False)
    report_count = Column(Integer, default=0, nullable=False)
    matching_signals = Column(JSON, default=list, nullable=False)
    masked_identifiers = Column(JSON, default=list, nullable=False)
    correlation_strength = Column(String(24), default="Moderate", nullable=False)  # Low | Moderate | High
    verification_status = Column(String(32), default="Pending Review", nullable=False)
    recommended_precautions = Column(JSON, default=list, nullable=False)
    is_demo_synthetic = Column(Boolean, default=False, nullable=False, index=True)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)

    relationships = relationship("CampaignRelationship", back_populates="cluster", cascade="all, delete-orphan")


class CampaignRelationship(Base):
    __tablename__ = "campaign_relationships"

    id = Column(Integer, primary_key=True, index=True)
    cluster_id = Column(Integer, ForeignKey("campaign_clusters.id", ondelete="CASCADE"), nullable=False, index=True)
    source_report_id = Column(Integer, ForeignKey("scam_reports.id", ondelete="CASCADE"), nullable=False, index=True)
    target_report_id = Column(Integer, ForeignKey("scam_reports.id", ondelete="CASCADE"), nullable=False, index=True)
    edge_type = Column(String(48), nullable=False)  # shared_domain | shared_phone | shared_upi | perceptual_hash_match | semantic_similarity
    masked_evidence = Column(String(220), nullable=False)
    similarity_score = Column(Float, nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    cluster = relationship("CampaignCluster", back_populates="relationships")


class MaskedEntityFingerprint(Base):
    __tablename__ = "masked_entity_fingerprints"

    id = Column(Integer, primary_key=True, index=True)
    report_id = Column(Integer, ForeignKey("scam_reports.id", ondelete="CASCADE"), nullable=False, index=True)
    entity_type = Column(String(32), nullable=False, index=True)  # domain | phone_hash | upi_hash | phash
    masked_value = Column(String(160), nullable=False)
    fingerprint_hash = Column(String(128), nullable=False, index=True)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    report = relationship("ScamReport", back_populates="fingerprints")


class GeneratedReport(Base):
    __tablename__ = "generated_reports"

    id = Column(Integer, primary_key=True, index=True)
    report_code = Column(String(48), unique=True, nullable=False, index=True)
    detection_record_id = Column(Integer, ForeignKey("detection_records.id", ondelete="CASCADE"), nullable=False, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True)
    file_format = Column(String(16), default="pdf", nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)
