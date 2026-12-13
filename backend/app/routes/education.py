from typing import Optional
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.database import get_db
from app.models.legal_chat import CyberLaw, ScamAwarenessAlert
from app.models.user import User, UserFeedback
from app.schemas.education import FeedbackCreateRequest
from app.utils.security import get_optional_user

router = APIRouter(tags=["Laws, Alerts & Feedback"])


@router.get("/tutorials")
def disabled_tutorials():
    raise HTTPException(status_code=410, detail="Video tutorials module was retired in TruthLens Digital Trust & Safety.")


@router.get("/quizzes")
def disabled_quizzes():
    raise HTTPException(status_code=410, detail="Interactive quizzes module was retired in TruthLens Digital Trust & Safety.")


@router.get("/tips")
@router.get("/tips/daily")
def disabled_tips():
    raise HTTPException(status_code=410, detail="Daily tips module was retired in TruthLens Digital Trust & Safety.")


@router.get("/laws")
def list_cyber_laws(
    category: Optional[str] = None,
    search: Optional[str] = None,
    db: Session = Depends(get_db),
):
    q = db.query(CyberLaw)
    if category and category != "all":
        q = q.filter(CyberLaw.category == category)
    if search:
        like = f"%{search.strip()}%"
        q = q.filter(
            CyberLaw.title.ilike(like)
            | CyberLaw.section_code.ilike(like)
            | CyberLaw.simple_explanation.ilike(like)
        )
    laws = q.order_by(CyberLaw.id.asc()).all()
    return {
        "disclaimer": "This legal information is provided strictly for general digital trust and legal awareness. It does not constitute professional legal advice.",
        "laws": [
            {
                "id": l.id,
                "title": l.title,
                "section_code": l.section_code,
                "category": l.category,
                "simple_explanation": l.simple_explanation,
                "example_scenario": l.example_scenario,
                "applicability": l.applicability,
                "fraud_categories": l.fraud_categories or [],
                "official_source_url": l.official_source_url,
                "last_verified_date": l.last_verified_date,
            }
            for l in laws
        ],
    }


@router.get("/alerts")
def list_scam_alerts(db: Session = Depends(get_db)):
    alerts = (
        db.query(ScamAwarenessAlert)
        .filter(ScamAwarenessAlert.is_active == True)
        .order_by(ScamAwarenessAlert.id.desc())
        .all()
    )
    return [
        {
            "id": a.id,
            "title": a.title,
            "category": a.category,
            "severity": a.severity,
            "summary": a.summary,
            "safety_action": a.safety_action,
            "source_name": a.source_name,
            "source_url": a.source_url,
            "published_date": a.published_date,
        }
        for a in alerts
    ]


@router.post("/feedback")
def submit_feedback(
    payload: FeedbackCreateRequest,
    db: Session = Depends(get_db),
    user: Optional[User] = Depends(get_optional_user),
):
    fb = UserFeedback(
        user_id=user.id if user else None,
        category=payload.category,
        subject=payload.subject.strip(),
        message=payload.message.strip(),
    )
    db.add(fb)
    db.commit()
    return {"message": "Thank you! Your feedback has been submitted to TruthLens administrators."}
