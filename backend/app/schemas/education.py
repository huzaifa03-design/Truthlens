from datetime import datetime
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field


class TutorialOut(BaseModel):
    id: int
    slug: str
    title: str
    category: str
    description: str
    video_url: str
    source_name: str
    thumbnail_url: Optional[str] = None
    duration_minutes: int
    difficulty: str
    captions_available: bool
    transcript_summary: Optional[str] = None
    related_quiz_category: Optional[str] = None
    watch_percent: float = 0.0
    completed: bool = False


class TutorialProgressRequest(BaseModel):
    tutorial_id: int
    watch_percent: float = Field(ge=0.0, le=100.0)
    completed: bool = False


class QuizQuestionOut(BaseModel):
    id: int
    category: str
    difficulty: str
    question_type: str
    question_text: str
    scenario_payload: Optional[Dict[str, Any]] = None
    options: List[str]
    is_educational_simulation: bool


class QuizAnswerItem(BaseModel):
    question_id: int
    selected_option_index: int


class QuizSubmitRequest(BaseModel):
    category: str = "all"
    difficulty: str = "all"
    answers: List[QuizAnswerItem] = Field(min_length=1)


class QuizAnswerFeedback(BaseModel):
    question_id: int
    question_text: str
    selected_option_index: int
    correct_option_index: int
    is_correct: bool
    explanation: str


class QuizSubmitResponse(BaseModel):
    attempt_id: Optional[int] = None
    total_questions: int
    correct_answers: int
    score_percent: float
    newly_earned_badges: List[str] = []
    feedback: List[QuizAnswerFeedback]


class TipOut(BaseModel):
    id: int
    title: str
    content: str
    category: str
    action_step: str
    day_order: int
    is_bookmarked: bool = False


class FeedbackCreateRequest(BaseModel):
    category: str = Field(default="general", max_length=64)
    subject: str = Field(min_length=3, max_length=200)
    message: str = Field(min_length=5, max_length=3000)


class ChatMessageRequest(BaseModel):
    message: str = Field(min_length=1, max_length=4000)
    conversation_id: Optional[int] = None
    language: str = Field(default="en", pattern="^(en|hi|kn)$")
    detection_context: Optional[Dict[str, Any]] = None
    external_ai_consent: bool = False


class ChatCitation(BaseModel):
    title: str
    organization: str
    source_url: str
    snippet: str


class ChatMessageOut(BaseModel):
    id: int
    role: str
    content: str
    citations: List[ChatCitation] = []
    mode_used: str
    created_at: datetime


class ChatResponseOut(BaseModel):
    conversation_id: int
    reply: ChatMessageOut
    suggested_questions: List[str] = []
