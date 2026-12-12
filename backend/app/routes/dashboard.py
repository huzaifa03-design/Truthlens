from typing import Optional
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from app.database import get_db
from app.models.detection import DetectionRecord
from app.models.education import (
    Achievement,
    BookmarkedTip,
    DailySafetyTip,
    QuizAttempt,
    Tutorial,
    TutorialProgress,
    UserAchievement,
)
from app.models.user import User
from app.services.awareness_service import compute_awareness_score
from app.utils.security import get_current_user, get_optional_user

router = APIRouter(tags=["Dashboard & Awareness Score"])


@router.get("/dashboard")
def get_dashboard(
    db: Session = Depends(get_db),
    user: Optional[User] = Depends(get_optional_user),
):
    total_tutorials = db.query(Tutorial).filter(Tutorial.is_published == True).count()
    total_tips = db.query(DailySafetyTip).count()

    if not user:
        return {
            "authenticated": False,
            "learning_progress": {
                "completed_tutorials": 0,
                "total_tutorials": total_tutorials,
                "quiz_attempts": 0,
                "bookmarked_tips": 0,
                "total_tips": total_tips,
                "current_streak": 0,
            },
            "awareness_score": None,
            "recent_detections": [],
            "quiz_history": [],
            "bookmarked_tips": [],
        }

    score_data = compute_awareness_score(db, user)
    recent_detections = (
        db.query(DetectionRecord)
        .filter(DetectionRecord.user_id == user.id)
        .order_by(DetectionRecord.created_at.desc())
        .limit(5)
        .all()
    )
    quiz_history = (
        db.query(QuizAttempt)
        .filter(QuizAttempt.user_id == user.id)
        .order_by(QuizAttempt.created_at.desc())
        .limit(10)
        .all()
    )
    bookmarks = (
        db.query(BookmarkedTip)
        .filter(BookmarkedTip.user_id == user.id)
        .order_by(BookmarkedTip.created_at.desc())
        .all()
    )
    completed_tuts = (
        db.query(TutorialProgress)
        .filter(TutorialProgress.user_id == user.id, TutorialProgress.completed == True)
        .count()
    )

    return {
        "authenticated": True,
        "learning_progress": {
            "completed_tutorials": completed_tuts,
            "total_tutorials": total_tutorials,
            "quiz_attempts": len(quiz_history),
            "bookmarked_tips": len(bookmarks),
            "total_tips": total_tips,
            "current_streak": user.current_streak,
        },
        "awareness_score": score_data,
        "recent_detections": [
            {
                "id": d.id,
                "modality": d.modality,
                "input_summary": d.input_summary,
                "risk_level": d.risk_level,
                "fraud_category": d.fraud_category,
                "created_at": d.created_at,
            }
            for d in recent_detections
        ],
        "quiz_history": [
            {
                "id": q.id,
                "category": q.category,
                "difficulty": q.difficulty,
                "score_percent": q.score_percent,
                "correct_answers": q.correct_answers,
                "total_questions": q.total_questions,
                "created_at": q.created_at,
            }
            for q in quiz_history
        ],
        "bookmarked_tips": [
            {
                "id": b.tip.id,
                "title": b.tip.title,
                "category": b.tip.category,
                "content": b.tip.content,
            }
            for b in bookmarks
            if b.tip
        ],
    }


@router.get("/awareness-score")
def get_awareness_score(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return compute_awareness_score(db, current_user)


@router.get("/achievements")
def get_achievements(
    db: Session = Depends(get_db),
    user: Optional[User] = Depends(get_optional_user),
):
    all_ach = db.query(Achievement).order_by(Achievement.id.asc()).all()
    earned_map = {}
    if user:
        for ua in db.query(UserAchievement).filter(UserAchievement.user_id == user.id).all():
            earned_map[ua.achievement_id] = ua.earned_at

    return [
        {
            "id": a.id,
            "code": a.code,
            "name": a.name,
            "description": a.description,
            "icon": a.icon,
            "earned": a.id in earned_map,
            "earned_at": earned_map.get(a.id),
        }
        for a in all_ach
    ]
