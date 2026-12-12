from datetime import datetime, timezone
from sqlalchemy import Boolean, Column, DateTime, Float, ForeignKey, Integer, JSON, String, Text, UniqueConstraint
from sqlalchemy.orm import relationship
from app.database import Base


def utcnow():
    return datetime.now(timezone.utc)


class Tutorial(Base):
    __tablename__ = "tutorials"

    id = Column(Integer, primary_key=True, index=True)
    slug = Column(String(120), unique=True, nullable=False, index=True)
    title = Column(String(220), nullable=False)
    category = Column(String(80), nullable=False, index=True)
    description = Column(Text, nullable=False)
    video_url = Column(String(500), nullable=False)
    source_name = Column(String(160), nullable=False)
    thumbnail_url = Column(String(500), nullable=True)
    duration_minutes = Column(Integer, default=5, nullable=False)
    difficulty = Column(String(24), default="Beginner", nullable=False)
    captions_available = Column(Boolean, default=True, nullable=False)
    transcript_summary = Column(Text, nullable=True)
    related_quiz_category = Column(String(80), nullable=True)
    is_published = Column(Boolean, default=True, nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)

    progress_records = relationship("TutorialProgress", back_populates="tutorial", cascade="all, delete-orphan")


class TutorialProgress(Base):
    __tablename__ = "tutorial_progress"
    __table_args__ = (UniqueConstraint("user_id", "tutorial_id", name="uq_user_tutorial"),)

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    tutorial_id = Column(Integer, ForeignKey("tutorials.id", ondelete="CASCADE"), nullable=False, index=True)
    watch_percent = Column(Float, default=0.0, nullable=False)
    completed = Column(Boolean, default=False, nullable=False)
    completed_at = Column(DateTime(timezone=True), nullable=True)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)

    user = relationship("User", back_populates="tutorial_progress")
    tutorial = relationship("Tutorial", back_populates="progress_records")


class QuizQuestion(Base):
    __tablename__ = "quiz_questions"

    id = Column(Integer, primary_key=True, index=True)
    category = Column(String(80), nullable=False, index=True)
    difficulty = Column(String(24), nullable=False, index=True)  # beginner | intermediate | advanced
    question_type = Column(String(32), nullable=False, index=True)  # mcq | true_false | scenario | identify_scam
    question_text = Column(Text, nullable=False)
    scenario_payload = Column(JSON, nullable=True)  # Educational simulated SMS/QR/ad preview
    options = Column(JSON, nullable=False)
    correct_option_index = Column(Integer, nullable=False)
    explanation = Column(Text, nullable=False)
    is_educational_simulation = Column(Boolean, default=False, nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)


class QuizAttempt(Base):
    __tablename__ = "quiz_attempts"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    category = Column(String(80), nullable=False, index=True)
    difficulty = Column(String(24), nullable=False)
    total_questions = Column(Integer, nullable=False)
    correct_answers = Column(Integer, nullable=False)
    score_percent = Column(Float, nullable=False)
    answers_detail = Column(JSON, default=list, nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False, index=True)

    user = relationship("User", back_populates="quiz_attempts")


class DailySafetyTip(Base):
    __tablename__ = "daily_safety_tips"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(180), nullable=False)
    content = Column(Text, nullable=False)
    category = Column(String(80), nullable=False, index=True)
    action_step = Column(String(300), nullable=False)
    day_order = Column(Integer, nullable=False, index=True)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    bookmarks = relationship("BookmarkedTip", back_populates="tip", cascade="all, delete-orphan")


class BookmarkedTip(Base):
    __tablename__ = "bookmarked_tips"
    __table_args__ = (UniqueConstraint("user_id", "tip_id", name="uq_user_tip"),)

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    tip_id = Column(Integer, ForeignKey("daily_safety_tips.id", ondelete="CASCADE"), nullable=False, index=True)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    user = relationship("User", back_populates="bookmarked_tips")
    tip = relationship("DailySafetyTip", back_populates="bookmarks")


class Achievement(Base):
    __tablename__ = "achievements"

    id = Column(Integer, primary_key=True, index=True)
    code = Column(String(64), unique=True, nullable=False, index=True)
    name = Column(String(120), nullable=False)
    description = Column(String(300), nullable=False)
    icon = Column(String(48), default="Award", nullable=False)
    criteria_type = Column(String(48), nullable=False)
    criteria_value = Column(Integer, default=1, nullable=False)

    user_achievements = relationship("UserAchievement", back_populates="achievement", cascade="all, delete-orphan")


class UserAchievement(Base):
    __tablename__ = "user_achievements"
    __table_args__ = (UniqueConstraint("user_id", "achievement_id", name="uq_user_achievement"),)

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    achievement_id = Column(Integer, ForeignKey("achievements.id", ondelete="CASCADE"), nullable=False, index=True)
    earned_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    user = relationship("User", back_populates="achievements")
    achievement = relationship("Achievement", back_populates="user_achievements")
