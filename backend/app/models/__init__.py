from app.models.user import User, UserPreference, UserFeedback
from app.models.detection import DetectionRecord, DetectionIndicator
from app.models.threat_intel import (
    ScamReport,
    CampaignCluster,
    CampaignRelationship,
    MaskedEntityFingerprint,
    GeneratedReport,
)
from app.models.education import (
    Tutorial,
    TutorialProgress,
    QuizQuestion,
    QuizAttempt,
    DailySafetyTip,
    BookmarkedTip,
    Achievement,
    UserAchievement,
)
from app.models.legal_chat import (
    LegalSource,
    CyberLaw,
    ChatConversation,
    ChatMessage,
    KnowledgeBaseDocument,
    ScamAwarenessAlert,
)

__all__ = [
    "User",
    "UserPreference",
    "UserFeedback",
    "DetectionRecord",
    "DetectionIndicator",
    "ScamReport",
    "CampaignCluster",
    "CampaignRelationship",
    "MaskedEntityFingerprint",
    "GeneratedReport",
    "Tutorial",
    "TutorialProgress",
    "QuizQuestion",
    "QuizAttempt",
    "DailySafetyTip",
    "BookmarkedTip",
    "Achievement",
    "UserAchievement",
    "LegalSource",
    "CyberLaw",
    "ChatConversation",
    "ChatMessage",
    "KnowledgeBaseDocument",
    "ScamAwarenessAlert",
]
