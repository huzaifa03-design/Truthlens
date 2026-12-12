from datetime import datetime
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field


class IndicatorOut(BaseModel):
    indicator_type: str
    severity: str
    description: str
    evidence: Optional[str] = None
    timestamp_seconds: Optional[float] = None


class LegalRefOut(BaseModel):
    title: str
    section_code: str
    official_source_url: str


class DetectionResultOut(BaseModel):
    id: Optional[int] = None
    job_id: Optional[str] = None
    modality: str
    status: str = "completed"
    progress_percent: int = 100
    progress_stage: str = "Completed"
    input_summary: str
    risk_level: str  # Low Risk | Suspicious | High Risk | Inconclusive
    fraud_category: str
    model_confidence: Optional[float] = None
    model_name: Optional[str] = None
    rule_risk_score: Optional[float] = None
    media_manipulation_status: Optional[str] = None
    indicators: List[IndicatorOut] = []
    explanation: str
    precautions: List[str] = []
    legal_references: List[LegalRefOut] = []
    recommended_tutorial_slug: Optional[str] = None
    metadata: Dict[str, Any] = {}
    safety_note: str = (
        "Low risk does not guarantee safety. Always verify financial requests or unexpected links through official channels."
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
