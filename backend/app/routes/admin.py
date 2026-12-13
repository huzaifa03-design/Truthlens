import json
from pathlib import Path
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import func
from sqlalchemy.orm import Session
from app.config import get_settings
from app.database import get_db
from app.models.detection import DetectionRecord
from app.models.education import DailySafetyTip, QuizQuestion, Tutorial
from app.models.legal_chat import CyberLaw, KnowledgeBaseDocument, ScamAwarenessAlert
from app.models.threat_intel import ScamReport
from app.models.user import User, UserFeedback
from app.services.rag_chatbot import invalidate_kb_index
from app.utils.security import require_admin

router = APIRouter(prefix="/admin", tags=["Admin Management"])
settings = get_settings()


class TutorialAdminIn(BaseModel):
    slug: str = Field(min_length=3, max_length=120)
    title: str = Field(min_length=3, max_length=220)
    category: str = Field(min_length=2, max_length=80)
    description: str = Field(min_length=5)
    video_url: str = Field(min_length=5, max_length=500)
    source_name: str = Field(min_length=2, max_length=160)
    duration_minutes: int = Field(default=5, ge=1, le=180)
    difficulty: str = Field(default="Beginner")
    transcript_summary: Optional[str] = None
    related_quiz_category: Optional[str] = None


class QuizAdminIn(BaseModel):
    category: str
    difficulty: str = Field(pattern="^(beginner|intermediate|advanced)$")
    question_type: str = Field(pattern="^(mcq|true_false|scenario|identify_scam)$")
    question_text: str
    options: List[str] = Field(min_length=2)
    correct_option_index: int = Field(ge=0)
    explanation: str
    is_educational_simulation: bool = False


class TipAdminIn(BaseModel):
    title: str
    content: str
    category: str
    action_step: str
    day_order: int = 1


class LawAdminIn(BaseModel):
    title: str
    section_code: str
    category: str
    simple_explanation: str
    example_scenario: str
    applicability: str
    fraud_categories: List[str] = []
    official_source_url: str
    last_verified_date: str


class AlertAdminIn(BaseModel):
    title: str
    category: str
    severity: str = "High"
    summary: str
    safety_action: str
    source_name: str
    source_url: str
    published_date: str


class KBDocAdminIn(BaseModel):
    doc_key: str
    title: str
    source_organization: str
    source_url: str
    category: str
    content: str
    last_verified_date: str


class FeedbackStatusIn(BaseModel):
    status: str = Field(pattern="^(open|reviewed|resolved)$")
    admin_notes: Optional[str] = None


@router.get("/stats")
def get_anonymized_stats(_admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    """Return strictly anonymized aggregate statistics (never exposing raw user messages or uploaded media)."""
    total_scans = db.query(DetectionRecord).count()
    by_modality = [
        {"modality": m, "count": c}
        for m, c in db.query(DetectionRecord.modality, func.count(DetectionRecord.id)).group_by(DetectionRecord.modality).all()
    ]
    by_risk = [
        {"risk_level": r, "count": c}
        for r, c in db.query(DetectionRecord.risk_level, func.count(DetectionRecord.id)).group_by(DetectionRecord.risk_level).all()
    ]
    by_category = [
        {"category": cat, "count": c}
        for cat, c in db.query(DetectionRecord.fraud_category, func.count(DetectionRecord.id))
        .group_by(DetectionRecord.fraud_category)
        .order_by(func.count(DetectionRecord.id).desc())
        .limit(10)
        .all()
    ]
    return {
        "total_scans": total_scans,
        "total_users": db.query(User).count(),
        "total_reports": db.query(ScamReport).count(),
        "total_tutorials": db.query(Tutorial).count(),
        "total_quiz_questions": db.query(QuizQuestion).count(),
        "total_tips": db.query(DailySafetyTip).count(),
        "by_modality": by_modality,
        "by_risk_level": by_risk,
        "top_fraud_categories": by_category,
    }


@router.get("/evaluations")
def get_model_evaluations(_admin: User = Depends(require_admin)):
    """Return actual saved ML evaluation JSON reports produced by training scripts."""
    reports = []
    eval_dir = Path(settings.EVAL_DIR)
    for json_file in sorted(eval_dir.glob("*.json")):
        if json_file.name == "registry_summary.json":
            continue
        try:
            data = json.loads(json_file.read_text(encoding="utf-8"))
            if isinstance(data, dict):
                reports.append({"filename": json_file.name, **data})
        except Exception:
            continue
    return {"reports": reports}


@router.post("/tutorials")
def create_tutorial(payload: TutorialAdminIn, _admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    if db.query(Tutorial).filter(Tutorial.slug == payload.slug).first():
        raise HTTPException(status_code=400, detail="Tutorial slug already exists.")
    tut = Tutorial(**payload.model_dump())
    db.add(tut)
    db.commit()
    db.refresh(tut)
    return tut


@router.put("/tutorials/{tutorial_id}")
def update_tutorial(tutorial_id: int, payload: TutorialAdminIn, _admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    tut = db.query(Tutorial).filter(Tutorial.id == tutorial_id).first()
    if not tut:
        raise HTTPException(status_code=404, detail="Tutorial not found.")
    for k, v in payload.model_dump().items():
        setattr(tut, k, v)
    db.commit()
    db.refresh(tut)
    return tut


@router.delete("/tutorials/{tutorial_id}")
def delete_tutorial(tutorial_id: int, _admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    tut = db.query(Tutorial).filter(Tutorial.id == tutorial_id).first()
    if not tut:
        raise HTTPException(status_code=404, detail="Tutorial not found.")
    db.delete(tut)
    db.commit()
    return {"message": "Tutorial removed."}


@router.post("/quizzes")
def create_quiz_question(payload: QuizAdminIn, _admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    q = QuizQuestion(**payload.model_dump())
    db.add(q)
    db.commit()
    db.refresh(q)
    return q


@router.delete("/quizzes/{question_id}")
def delete_quiz_question(question_id: int, _admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    q = db.query(QuizQuestion).filter(QuizQuestion.id == question_id).first()
    if not q:
        raise HTTPException(status_code=404, detail="Quiz question not found.")
    db.delete(q)
    db.commit()
    return {"message": "Quiz question deleted."}


@router.post("/tips")
def create_tip(payload: TipAdminIn, _admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    tip = DailySafetyTip(**payload.model_dump())
    db.add(tip)
    db.commit()
    db.refresh(tip)
    return tip


@router.delete("/tips/{tip_id}")
def delete_tip(tip_id: int, _admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    tip = db.query(DailySafetyTip).filter(DailySafetyTip.id == tip_id).first()
    if not tip:
        raise HTTPException(status_code=404, detail="Tip not found.")
    db.delete(tip)
    db.commit()
    return {"message": "Tip deleted."}


@router.post("/laws")
def create_law(payload: LawAdminIn, _admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    law = CyberLaw(**payload.model_dump())
    db.add(law)
    db.commit()
    db.refresh(law)
    return law


@router.put("/laws/{law_id}")
def update_law(law_id: int, payload: LawAdminIn, _admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    law = db.query(CyberLaw).filter(CyberLaw.id == law_id).first()
    if not law:
        raise HTTPException(status_code=404, detail="Law entry not found.")
    for k, v in payload.model_dump().items():
        setattr(law, k, v)
    db.commit()
    db.refresh(law)
    return law


@router.delete("/laws/{law_id}")
def delete_law(law_id: int, _admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    law = db.query(CyberLaw).filter(CyberLaw.id == law_id).first()
    if not law:
        raise HTTPException(status_code=404, detail="Law entry not found.")
    db.delete(law)
    db.commit()
    return {"message": "Law entry deleted."}


@router.post("/alerts")
def create_alert(payload: AlertAdminIn, _admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    alert = ScamAwarenessAlert(**payload.model_dump())
    db.add(alert)
    db.commit()
    db.refresh(alert)
    return alert


@router.delete("/alerts/{alert_id}")
def delete_alert(alert_id: int, _admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    alert = db.query(ScamAwarenessAlert).filter(ScamAwarenessAlert.id == alert_id).first()
    if not alert:
        raise HTTPException(status_code=404, detail="Alert not found.")
    db.delete(alert)
    db.commit()
    return {"message": "Alert deleted."}


@router.get("/kb-documents")
def list_kb_docs(_admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    return db.query(KnowledgeBaseDocument).order_by(KnowledgeBaseDocument.id.asc()).all()


@router.post("/kb-documents")
def create_kb_doc(payload: KBDocAdminIn, _admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    doc = KnowledgeBaseDocument(**payload.model_dump())
    db.add(doc)
    db.commit()
    db.refresh(doc)
    invalidate_kb_index()
    return doc


@router.delete("/kb-documents/{doc_id}")
def delete_kb_doc(doc_id: int, _admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    doc = db.query(KnowledgeBaseDocument).filter(KnowledgeBaseDocument.id == doc_id).first()
    if not doc:
        raise HTTPException(status_code=404, detail="Knowledge-base document not found.")
    db.delete(doc)
    db.commit()
    invalidate_kb_index()
    return {"message": "Knowledge-base document deleted."}


@router.get("/reports")
def list_scam_reports_admin(_admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    rows = db.query(ScamReport).order_by(ScamReport.created_at.desc()).limit(100).all()
    return [
        {
            "id": r.id,
            "report_uid": r.report_uid,
            "modality": r.modality,
            "scam_category": r.scam_category,
            "masked_summary": r.masked_summary,
            "moderation_status": r.moderation_status,
            "consent_for_intel": r.consent_for_intel,
            "is_demo_synthetic": r.is_demo_synthetic,
            "created_at": r.created_at,
        }
        for r in rows
    ]


@router.get("/feedback")
def list_feedback(_admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    items = db.query(UserFeedback).order_by(UserFeedback.created_at.desc()).all()
    return [
        {
            "id": f.id,
            "category": f.category,
            "subject": f.subject,
            "message": f.message,
            "status": f.status,
            "admin_notes": f.admin_notes,
            "created_at": f.created_at,
        }
        for f in items
    ]


@router.put("/feedback/{feedback_id}")
def update_feedback_status(
    feedback_id: int,
    payload: FeedbackStatusIn,
    _admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    fb = db.query(UserFeedback).filter(UserFeedback.id == feedback_id).first()
    if not fb:
        raise HTTPException(status_code=404, detail="Feedback item not found.")
    fb.status = payload.status
    if payload.admin_notes is not None:
        fb.admin_notes = payload.admin_notes
    db.commit()
    return {"message": "Feedback updated."}
