"""Puntuación final, una por sesión de juego."""
from sqlalchemy import Column, DateTime, ForeignKey, Integer, JSON, String
from app.db import Base

class Score(Base):
    __tablename__ = "scores"
    id = Column(Integer, primary_key=True)
    session_id = Column(String, unique=True, nullable=False)
    category = Column(String, index=True, nullable=False)
    user = Column(String(80), nullable=False)
    moves = Column(Integer, nullable=False)
    time_seconds = Column(Integer, nullable=False)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    mode = Column(String(20), nullable=False, server_default="memory")
    word_ids = Column(JSON, nullable=False, server_default="[]")
    completed_at = Column(DateTime(timezone=True), nullable=True)
