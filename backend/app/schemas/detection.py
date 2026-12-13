from datetime import datetime
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field


class IndicatorOut(BaseModel):
    indicator_type: str
    source_modality: str = "text"
    severity: str
    description: str
    evidence: Optional[str] = None
    model_or_rule: Optional[str] = None
    confidence: Optional[float] = None
    bounding_box: Optional[List[float]] = None
    timestamp_seconds: Optional[float] = None
    timestamp_end_seconds: Optional[float] = None


class LegalRefOut(BaseModel):
    title: str
    section_code: str
    official_source_url: str


class DetectionResultOut(BaseModel):
    id: Optional[int] = None
    analysis_uid: Optional[str] = None
    job_id: Optional[str] = None
    modality: str
    status: str = "completed"
    progress_percent: int = 100
    progress_stage: str = "Completed"
    input_summary: str

    # Dual independent risk assessments
    risk_level: str  # Fraud risk alias
    fraud_risk_level: str
    manipulation_risk_level: str = "Not Applicable"
    fraud_category: str

    model_confidence: Optional[float] = None
    manipulation_model_confidence: Optional[float] = None
    model_name: Optional[str] = None
    model_version: Optional[str] = None
    model_availability: Optional[str] = None
    rule_risk_score: Optional[float] = None
    media_manipulation_status: Optional[str] = None
    processing_time_ms: Optional[float] = None
    limitations: Optional[str] = None

    provenance_status: Optional[str] = None
    provenance: Dict[str, Any] = {}
    audio_analysis: Dict[str, Any] = {}
    highlighted_phrases: List[Dict[str, Any]] = []

    indicators: List[IndicatorOut] = []
    explanation: str
    precautions: List[str] = []
    legal_references: List[LegalRefOut] = []
    metadata: Dict[str, Any] = {}
    safety_note: str = (
        "Low risk does not guarantee safety. AI-assisted assessments are informational only and do not constitute forensic or legal proof."
    )
    created_at: Optional[datetime] = None


class URLDetectRequest(BaseModel):
    url: str = Field(min_length=4, max_length=2048)
    check_reputation: bool = False
    external_consent: bool = False


class TextDetectRequest(BaseModel):
    text: str = Field(min_length=3, max_length=10000)
    channel: str = Field(default="message", max_length=40)


class QRDetectRequest(BaseModel):
    payload: str = Field(min_length=1, max_length=4096)


class ScamReportCreateRequest(BaseModel):
    modality: str = Field(pattern="^(url|text|image|video|audio|qr)$")
    scam_category: str = Field(min_length=2, max_length=100)
    description: str = Field(min_length=5, max_length=2000)
    evidence_text: str = Field(default="", max_length=4000)
    perceptual_hash: Optional[str] = None
    detection_record_id: Optional[int] = None
    consent_for_intel: bool = False


class ReportModerationRequest(BaseModel):
    moderation_status: str = Field(pattern="^(pending_verification|verified|rejected|inconclusive)$")
