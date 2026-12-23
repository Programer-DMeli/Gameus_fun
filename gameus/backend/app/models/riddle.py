"""Contenido de acertijos e intentos persistentes."""
from sqlalchemy import Boolean, CheckConstraint, Column, DateTime, ForeignKey, Integer, JSON, String, Text

from app.db import Base


class RiddleContent(Base):
    __tablename__ = "riddles"

    id = Column(String(80), primary_key=True)
    title = Column(String(160), nullable=False)
    topic = Column(String(20), index=True, nullable=False)
    difficulty = Column(String(20), nullable=False)
    question = Column(Text, nullable=False)
    choices = Column(JSON, nullable=False)
    correct_option_id = Column(String(20), nullable=False)
    explanation = Column(Text, nullable=False)


class RiddleAttempt(Base):
    __tablename__ = "riddle_attempts"
    __table_args__ = (
        CheckConstraint(
            "(completed_at IS NULL AND selected_option_id IS NULL AND is_correct IS NULL) OR "
            "(completed_at IS NOT NULL AND selected_option_id IS NOT NULL AND is_correct IS NOT NULL)",
            name="riddle_attempt_completion",
        ),
    )

    id = Column(String(36), primary_key=True)
    riddle_id = Column(String(80), ForeignKey("riddles.id"), index=True, nullable=False)
    user_id = Column(Integer, ForeignKey("users.id"), index=True, nullable=True)
    started_at = Column(DateTime(timezone=True), nullable=False)
    completed_at = Column(DateTime(timezone=True), nullable=True)
    selected_option_id = Column(String(20), nullable=True)
    is_correct = Column(Boolean, nullable=True)
