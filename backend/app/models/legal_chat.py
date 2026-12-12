from datetime import datetime, timezone
from sqlalchemy import Boolean, Column, DateTime, ForeignKey, Integer, JSON, String, Text
from sqlalchemy.orm import relationship
from app.database import Base


def utcnow():
    return datetime.now(timezone.utc)


class LegalSource(Base):
    __tablename__ = "legal_sources"

    id = Column(Integer, primary_key=True, index=True)
    authority_name = Column(String(180), nullable=False)
    document_title = Column(String(240), nullable=False)
    official_url = Column(String(500), nullable=False)
    last_verified_date = Column(String(32), nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    laws = relationship("CyberLaw", back_populates="source")


class CyberLaw(Base):
    __tablename__ = "cyber_laws"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(220), nullable=False)
    section_code = Column(String(80), nullable=False, index=True)
    category = Column(String(80), nullable=False, index=True)
    simple_explanation = Column(Text, nullable=False)
    example_scenario = Column(Text, nullable=False)
    applicability = Column(Text, nullable=False)
    fraud_categories = Column(JSON, default=list, nullable=False)
    source_id = Column(Integer, ForeignKey("legal_sources.id", ondelete="SET NULL"), nullable=True)
    official_source_url = Column(String(500), nullable=False)
    last_verified_date = Column(String(32), nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)

    source = relationship("LegalSource", back_populates="laws")


class ChatConversation(Base):
    __tablename__ = "chat_conversations"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=True, index=True)
    session_key = Column(String(120), nullable=True, index=True)
    title = Column(String(200), default="SafeNet AI Session", nullable=False)
    language = Column(String(10), default="en", nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)

    user = relationship("User", back_populates="conversations")
    messages = relationship("ChatMessage", back_populates="conversation", cascade="all, delete-orphan")


class ChatMessage(Base):
    __tablename__ = "chat_messages"

    id = Column(Integer, primary_key=True, index=True)
    conversation_id = Column(Integer, ForeignKey("chat_conversations.id", ondelete="CASCADE"), nullable=False, index=True)
    role = Column(String(20), nullable=False)  # user | assistant
    content = Column(Text, nullable=False)
    citations = Column(JSON, default=list, nullable=False)
    mode_used = Column(String(48), default="knowledge_base_faq", nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    conversation = relationship("ChatConversation", back_populates="messages")


class KnowledgeBaseDocument(Base):
    __tablename__ = "knowledge_base_documents"

    id = Column(Integer, primary_key=True, index=True)
    doc_key = Column(String(120), unique=True, nullable=False, index=True)
    title = Column(String(240), nullable=False)
    source_organization = Column(String(160), nullable=False)
    source_url = Column(String(500), nullable=False)
    category = Column(String(80), nullable=False, index=True)
    content = Column(Text, nullable=False)
    last_verified_date = Column(String(32), nullable=False)
    is_active = Column(Boolean, default=True, nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)


class ScamAwarenessAlert(Base):
    __tablename__ = "scam_awareness_alerts"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(220), nullable=False)
    category = Column(String(80), nullable=False, index=True)
    severity = Column(String(24), default="High", nullable=False)
    summary = Column(Text, nullable=False)
    safety_action = Column(Text, nullable=False)
    source_name = Column(String(160), nullable=False)
    source_url = Column(String(500), nullable=False)
    published_date = Column(String(32), nullable=False)
    is_active = Column(Boolean, default=True, nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)
