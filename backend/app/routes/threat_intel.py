import json
from pathlib import Path
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.config import get_settings
from app.database import get_db
from app.models.threat_intel import ScamReport
from app.models.user import User
from app.schemas.detection import ReportModerationRequest, ScamReportCreateRequest
from app.services.campaign_service import (
    create_scam_report_entry,
    get_threat_intel_payload,
    rebuild_campaign_clusters,
)
from app.utils.security import get_optional_user, require_admin
from ml.inference.model_registry import get_model_registry_status

router = APIRouter(tags=["Threat Intelligence & Model Registry"])
settings = get_settings()


@router.get("/threat-intelligence/campaigns")
def list_campaigns(include_demo: bool = False, db: Session = Depends(get_db)):
    return get_threat_intel_payload(db, include_demo=include_demo)


@router.post("/threat-intelligence/report")
def submit_scam_report(
    payload: ScamReportCreateRequest,
    db: Session = Depends(get_db),
    user: Optional[User] = Depends(get_optional_user),
):
    report = create_scam_report_entry(
        db,
        user_id=user.id if user else None,
        modality=payload.modality,
        scam_category=payload.scam_category,
        description=payload.description,
        evidence_text=payload.evidence_text,
        perceptual_hash=payload.perceptual_hash,
        detection_record_id=payload.detection_record_id,
        consent_for_intel=payload.consent_for_intel,
        moderation_status="pending_verification",
        is_demo_synthetic=False,
    )
    if payload.consent_for_intel:
        rebuild_campaign_clusters(db, include_demo=False)

    return {
        "message": "Scam report submitted for moderation.",
        "report_uid": report.report_uid,
        "moderation_status": report.moderation_status,
        "consent_for_intel": report.consent_for_intel,
    }


@router.put("/admin/reports/{report_id}/moderate")
def moderate_scam_report(
    report_id: int,
    payload: ReportModerationRequest,
    _admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    report = db.query(ScamReport).filter(ScamReport.id == report_id).first()
    if not report:
        raise HTTPException(status_code=404, detail="Scam report not found.")
    report.moderation_status = payload.moderation_status
    db.commit()
    rebuild_campaign_clusters(db, include_demo=False)
    return {"message": "Report moderation status updated.", "moderation_status": report.moderation_status}


@router.get("/models/status")
def models_status():
    return {"models": get_model_registry_status()}


@router.get("/models/metrics")
def models_metrics():
    reports = []
    for f in sorted(Path(settings.EVAL_DIR).glob("*.json")):
        if f.name == "registry_summary.json":
            continue
        try:
            loaded = json.loads(f.read_text(encoding="utf-8"))
            if isinstance(loaded, dict):
                reports.append({"filename": f.name, **loaded})
        except Exception:
            continue
    return {"reports": reports}
