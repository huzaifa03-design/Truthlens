from typing import Optional
from fastapi import APIRouter, Depends
from sqlalchemy import func
from sqlalchemy.orm import Session
from app.database import get_db
from app.models.detection import DetectionRecord
from app.models.threat_intel import CampaignCluster, ScamReport
from app.models.user import User
from app.utils.security import get_optional_user

router = APIRouter(tags=["TruthLens Dashboard"])


@router.get("/dashboard")
def get_dashboard(
    db: Session = Depends(get_db),
    user: Optional[User] = Depends(get_optional_user),
):
    """Return genuine database statistics, emerging scam categories, and user analysis history."""
    total_analyses = db.query(DetectionRecord).count()
    high_risk_count = db.query(DetectionRecord).filter(DetectionRecord.risk_level == "High Risk").count()
    by_modality = [
        {"modality": m, "count": c}
        for m, c in db.query(DetectionRecord.modality, func.count(DetectionRecord.id)).group_by(DetectionRecord.modality).all()
    ]
    emerging_categories = [
        {"category": cat, "count": c}
        for cat, c in db.query(DetectionRecord.fraud_category, func.count(DetectionRecord.id))
        .filter(DetectionRecord.fraud_category != "No Immediate Threat Indicators", DetectionRecord.fraud_category != "Processing")
        .group_by(DetectionRecord.fraud_category)
        .order_by(func.count(DetectionRecord.id).desc())
        .limit(6)
        .all()
    ]
    real_reports_count = db.query(ScamReport).filter(ScamReport.is_demo_synthetic == False).count()
    real_clusters_count = db.query(CampaignCluster).filter(CampaignCluster.is_demo_synthetic == False).count()

    recent_detections = []
    if user:
        rows = (
            db.query(DetectionRecord)
            .filter(DetectionRecord.user_id == user.id)
            .order_by(DetectionRecord.created_at.desc())
            .limit(6)
            .all()
        )
        recent_detections = [
            {
                "id": d.id,
                "analysis_uid": d.analysis_uid or f"TL-{d.id}",
                "modality": d.modality,
                "input_summary": d.input_summary,
                "risk_level": d.fraud_risk_level or d.risk_level,
                "manipulation_risk_level": d.manipulation_risk_level or d.media_manipulation_status or "Not Applicable",
                "fraud_category": d.fraud_category,
                "created_at": d.created_at,
            }
            for d in rows
        ]

    return {
        "authenticated": bool(user),
        "actual_stats": {
            "total_analyses": total_analyses,
            "high_risk_detected": high_risk_count,
            "by_modality": by_modality,
            "community_reports": real_reports_count,
            "active_campaign_clusters": real_clusters_count,
        },
        "emerging_scam_categories": emerging_categories,
        "recent_detections": recent_detections,
    }
