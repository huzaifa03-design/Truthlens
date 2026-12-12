from typing import Any, Dict, List
from sqlalchemy.orm import Session
from app.models.detection import DetectionRecord
from app.models.education import (
    Achievement,
    BookmarkedTip,
    QuizAttempt,
    Tutorial,
    TutorialProgress,
    UserAchievement,
)
from app.models.user import User


def compute_awareness_score(db: Session, user: User) -> Dict[str, Any]:
    """
    Documented Personal Cyber Awareness Score Formula (0 - 100):
      - Quiz Mastery (50% weight): Average quiz score across completed attempts (scaled 0-50).
      - Module Completion (30% weight): Completed tutorials / total published tutorials (scaled 0-30).
      - Learning Consistency & Practice (20% weight): Up to 10 pts from streak (>=5 days = 10 pts)
        and up to 10 pts from active quiz/tutorial engagement breadth (distinct categories practiced).
    NOTE: This score measures educational engagement and quiz performance only.
    It is NOT a validated probability or guarantee of avoiding real-world fraud victimization.
    """
    attempts = (
        db.query(QuizAttempt)
        .filter(QuizAttempt.user_id == user.id)
        .order_by(QuizAttempt.created_at.asc())
        .all()
    )
    total_tutorials = db.query(Tutorial).filter(Tutorial.is_published == True).count() or 1
    completed_progress = (
        db.query(TutorialProgress)
        .filter(TutorialProgress.user_id == user.id, TutorialProgress.completed == True)
        .all()
    )

    avg_quiz = (sum(a.score_percent for a in attempts) / len(attempts)) if attempts else 0.0
    quiz_component = round((avg_quiz / 100.0) * 50.0, 1)

    completion_ratio = min(1.0, len(completed_progress) / total_tutorials)
    tutorial_component = round(completion_ratio * 30.0, 1)

    streak_pts = min(10.0, float(user.current_streak or 0) * 2.0)
    distinct_cats = len({a.category for a in attempts})
    breadth_pts = min(10.0, float(distinct_cats) * 2.5)
    consistency_component = round(streak_pts + breadth_pts, 1)

    overall_score = round(min(100.0, quiz_component + tutorial_component + consistency_component), 1)

    # Category-wise quiz performance
    cat_map: Dict[str, List[float]] = {}
    for a in attempts:
        cat_map.setdefault(a.category, []).append(a.score_percent)

    category_performance = [
        {
            "category": cat,
            "average_score": round(sum(vals) / len(vals), 1),
            "attempts": len(vals),
        }
        for cat, vals in sorted(cat_map.items())
    ]

    strengths = [c["category"] for c in category_performance if c["average_score"] >= 75.0]
    areas_for_improvement = [c["category"] for c in category_performance if c["average_score"] < 75.0]

    # Improvement trend (last 6 attempts)
    trend = [
        {"attempt": idx + 1, "score": round(a.score_percent, 1), "category": a.category}
        for idx, a in enumerate(attempts[-6:])
    ]

    completed_ids = {p.tutorial_id for p in completed_progress}
    recommended_tutorials = (
        db.query(Tutorial)
        .filter(Tutorial.is_published == True, ~Tutorial.id.in_(completed_ids) if completed_ids else True)
        .limit(3)
        .all()
    )

    return {
        "overall_score": overall_score,
        "components": {
            "quiz_mastery_50": quiz_component,
            "module_completion_30": tutorial_component,
            "consistency_and_breadth_20": consistency_component,
        },
        "formula_documentation": (
            "Score (0-100) = 50% Average Quiz Performance + 30% Tutorial Completion Ratio + "
            "20% Learning Streak & Category Practice Breadth. This metric reflects educational progress only "
            "and does not represent a validated probability of becoming a fraud victim."
        ),
        "category_performance": category_performance,
        "strengths": strengths,
        "areas_for_improvement": areas_for_improvement,
        "improvement_trend": trend,
        "completed_tutorials_count": len(completed_progress),
        "total_tutorials_count": total_tutorials,
        "quiz_attempts_count": len(attempts),
        "recommended_tutorials": [
            {"id": t.id, "slug": t.slug, "title": t.title, "category": t.category}
            for t in recommended_tutorials
        ],
    }


def evaluate_and_award_achievements(db: Session, user: User) -> List[str]:
    """Check user milestones and award any newly unlocked achievement badges."""
    all_achievements = db.query(Achievement).all()
    already_earned = {
        ua.achievement_id
        for ua in db.query(UserAchievement).filter(UserAchievement.user_id == user.id).all()
    }

    scan_count = db.query(DetectionRecord).filter(DetectionRecord.user_id == user.id).count()
    attempts = db.query(QuizAttempt).filter(QuizAttempt.user_id == user.id).all()
    quiz_count = len(attempts)
    max_quiz = max((a.score_percent for a in attempts), default=0.0)
    tutorial_count = (
        db.query(TutorialProgress)
        .filter(TutorialProgress.user_id == user.id, TutorialProgress.completed == True)
        .count()
    )
    bookmark_count = db.query(BookmarkedTip).filter(BookmarkedTip.user_id == user.id).count()

    metrics = {
        "scans": scan_count,
        "quizzes": quiz_count,
        "quiz_high_score": max_quiz,
        "tutorials": tutorial_count,
        "bookmarks": bookmark_count,
        "streak": user.current_streak or 0,
    }

    newly_earned: List[str] = []
    for ach in all_achievements:
        if ach.id in already_earned:
            continue
        val = metrics.get(ach.criteria_type, 0)
        if val >= ach.criteria_value:
            db.add(UserAchievement(user_id=user.id, achievement_id=ach.id))
            newly_earned.append(ach.name)

    if newly_earned:
        db.commit()
    return newly_earned
