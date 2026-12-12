from datetime import datetime, timezone
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.database import get_db
from app.models.education import (
    BookmarkedTip,
    DailySafetyTip,
    QuizAttempt,
    QuizQuestion,
    Tutorial,
    TutorialProgress,
)
from app.models.legal_chat import CyberLaw, ScamAwarenessAlert
from app.models.user import User, UserFeedback
from app.schemas.education import (
    FeedbackCreateRequest,
    QuizAnswerFeedback,
    QuizQuestionOut,
    QuizSubmitRequest,
    QuizSubmitResponse,
    TipOut,
    TutorialOut,
    TutorialProgressRequest,
)
from app.services.awareness_service import evaluate_and_award_achievements
from app.utils.security import get_current_user, get_optional_user

router = APIRouter(tags=["Education & Awareness"])


@router.get("/tutorials", response_model=List[TutorialOut])
def list_tutorials(
    category: Optional[str] = None,
    search: Optional[str] = None,
    db: Session = Depends(get_db),
    user: Optional[User] = Depends(get_optional_user),
):
    q = db.query(Tutorial).filter(Tutorial.is_published == True)
    if category and category != "all":
        q = q.filter(Tutorial.category == category)
    if search:
        like = f"%{search.strip()}%"
        q = q.filter(Tutorial.title.ilike(like) | Tutorial.description.ilike(like))
    tutorials = q.order_by(Tutorial.id.asc()).all()

    prog_map = {}
    if user:
        for p in db.query(TutorialProgress).filter(TutorialProgress.user_id == user.id).all():
            prog_map[p.tutorial_id] = p

    return [
        TutorialOut(
            id=t.id,
            slug=t.slug,
            title=t.title,
            category=t.category,
            description=t.description,
            video_url=t.video_url,
            source_name=t.source_name,
            thumbnail_url=t.thumbnail_url,
            duration_minutes=t.duration_minutes,
            difficulty=t.difficulty,
            captions_available=t.captions_available,
            transcript_summary=t.transcript_summary,
            related_quiz_category=t.related_quiz_category,
            watch_percent=prog_map[t.id].watch_percent if t.id in prog_map else 0.0,
            completed=prog_map[t.id].completed if t.id in prog_map else False,
        )
        for t in tutorials
    ]


@router.post("/tutorials/progress")
def update_tutorial_progress(
    payload: TutorialProgressRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    tut = db.query(Tutorial).filter(Tutorial.id == payload.tutorial_id).first()
    if not tut:
        raise HTTPException(status_code=404, detail="Tutorial not found.")

    prog = (
        db.query(TutorialProgress)
        .filter(TutorialProgress.user_id == current_user.id, TutorialProgress.tutorial_id == tut.id)
        .first()
    )
    if not prog:
        prog = TutorialProgress(user_id=current_user.id, tutorial_id=tut.id)
        db.add(prog)

    prog.watch_percent = max(prog.watch_percent or 0.0, payload.watch_percent)
    if payload.completed or payload.watch_percent >= 95.0:
        prog.completed = True
        prog.watch_percent = 100.0
        prog.completed_at = datetime.now(timezone.utc)
    db.commit()

    badges = evaluate_and_award_achievements(db, current_user)
    return {"message": "Tutorial progress saved.", "completed": prog.completed, "newly_earned_badges": badges}


@router.get("/quizzes", response_model=List[QuizQuestionOut])
def get_quizzes(
    category: Optional[str] = None,
    difficulty: Optional[str] = None,
    question_type: Optional[str] = None,
    limit: int = 55,
    db: Session = Depends(get_db),
):
    q = db.query(QuizQuestion)
    if category and category != "all":
        q = q.filter(QuizQuestion.category == category)
    if difficulty and difficulty != "all":
        q = q.filter(QuizQuestion.difficulty == difficulty.lower())
    if question_type and question_type != "all":
        q = q.filter(QuizQuestion.question_type == question_type.lower())
    rows = q.order_by(QuizQuestion.id.asc()).limit(min(100, limit)).all()
    return [
        QuizQuestionOut(
            id=r.id,
            category=r.category,
            difficulty=r.difficulty,
            question_type=r.question_type,
            question_text=r.question_text,
            scenario_payload=r.scenario_payload,
            options=r.options,
            is_educational_simulation=r.is_educational_simulation,
        )
        for r in rows
    ]


@router.post("/quizzes/submit", response_model=QuizSubmitResponse)
def submit_quiz(
    payload: QuizSubmitRequest,
    db: Session = Depends(get_db),
    user: Optional[User] = Depends(get_optional_user),
):
    ids = [a.question_id for a in payload.answers]
    questions = {q.id: q for q in db.query(QuizQuestion).filter(QuizQuestion.id.in_(ids)).all()}
    if not questions:
        raise HTTPException(status_code=400, detail="No valid quiz questions submitted.")

    feedback: List[QuizAnswerFeedback] = []
    correct = 0
    for ans in payload.answers:
        q = questions.get(ans.question_id)
        if not q:
            continue
        is_ok = ans.selected_option_index == q.correct_option_index
        if is_ok:
            correct += 1
        feedback.append(
            QuizAnswerFeedback(
                question_id=q.id,
                question_text=q.question_text,
                selected_option_index=ans.selected_option_index,
                correct_option_index=q.correct_option_index,
                is_correct=is_ok,
                explanation=q.explanation,
            )
        )

    total = len(feedback)
    score_pct = round((correct / total) * 100.0, 1) if total else 0.0
    attempt_id = None
    badges: List[str] = []

    if user is not None and total > 0:
        attempt = QuizAttempt(
            user_id=user.id,
            category=payload.category,
            difficulty=payload.difficulty,
            total_questions=total,
            correct_answers=correct,
            score_percent=score_pct,
            answers_detail=[f.model_dump() for f in feedback],
        )
        db.add(attempt)
        db.commit()
        db.refresh(attempt)
        attempt_id = attempt.id
        badges = evaluate_and_award_achievements(db, user)

    return QuizSubmitResponse(
        attempt_id=attempt_id,
        total_questions=total,
        correct_answers=correct,
        score_percent=score_pct,
        newly_earned_badges=badges,
        feedback=feedback,
    )


@router.get("/tips", response_model=List[TipOut])
def list_tips(
    category: Optional[str] = None,
    bookmarked_only: bool = False,
    db: Session = Depends(get_db),
    user: Optional[User] = Depends(get_optional_user),
):
    q = db.query(DailySafetyTip)
    if category and category != "all":
        q = q.filter(DailySafetyTip.category == category)
    tips = q.order_by(DailySafetyTip.day_order.asc()).all()

    bm_ids = set()
    if user:
        bm_ids = {b.tip_id for b in db.query(BookmarkedTip).filter(BookmarkedTip.user_id == user.id).all()}

    out = [
        TipOut(
            id=t.id,
            title=t.title,
            content=t.content,
            category=t.category,
            action_step=t.action_step,
            day_order=t.day_order,
            is_bookmarked=t.id in bm_ids,
        )
        for t in tips
    ]
    if bookmarked_only:
        out = [t for t in out if t.is_bookmarked]
    return out


@router.get("/tips/daily", response_model=TipOut)
def get_daily_tip(
    db: Session = Depends(get_db),
    user: Optional[User] = Depends(get_optional_user),
):
    tips = db.query(DailySafetyTip).order_by(DailySafetyTip.day_order.asc()).all()
    if not tips:
        raise HTTPException(status_code=404, detail="No safety tips available.")
    day_of_year = datetime.now(timezone.utc).timetuple().tm_yday
    tip = tips[day_of_year % len(tips)]
    is_bm = False
    if user:
        is_bm = (
            db.query(BookmarkedTip)
            .filter(BookmarkedTip.user_id == user.id, BookmarkedTip.tip_id == tip.id)
            .first()
            is not None
        )
    return TipOut(
        id=tip.id,
        title=tip.title,
        content=tip.content,
        category=tip.category,
        action_step=tip.action_step,
        day_order=tip.day_order,
        is_bookmarked=is_bm,
    )


@router.post("/tips/{tip_id}/bookmark")
def toggle_tip_bookmark(
    tip_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    tip = db.query(DailySafetyTip).filter(DailySafetyTip.id == tip_id).first()
    if not tip:
        raise HTTPException(status_code=404, detail="Tip not found.")

    existing = (
        db.query(BookmarkedTip)
        .filter(BookmarkedTip.user_id == current_user.id, BookmarkedTip.tip_id == tip_id)
        .first()
    )
    if existing:
        db.delete(existing)
        db.commit()
        return {"bookmarked": False}

    db.add(BookmarkedTip(user_id=current_user.id, tip_id=tip_id))
    db.commit()
    badges = evaluate_and_award_achievements(db, current_user)
    return {"bookmarked": True, "newly_earned_badges": badges}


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
        "disclaimer": "This legal information is provided strictly for general cybersecurity awareness and educational purposes. It does not constitute professional legal advice.",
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
    return {"message": "Thank you! Your feedback has been submitted to SafeNet administrators."}
