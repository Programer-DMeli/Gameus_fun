"""Colecciones, palabras y biblioteca personal de vocabulario."""
from sqlalchemy import Column, DateTime, ForeignKey, Integer, String, Text, func

from app.db import Base


class VocabularyCollection(Base):
    __tablename__ = "vocabulary_collections"

    id = Column(String(80), primary_key=True)
    title = Column(String(160), nullable=False)
    description = Column(Text, nullable=False)
    language = Column(String(10), nullable=False)
    level = Column(String(20), nullable=False)


class VocabularyWord(Base):
    __tablename__ = "vocabulary_words"

    id = Column(String(80), primary_key=True)
    collection_id = Column(String(80), ForeignKey("vocabulary_collections.id"), index=True, nullable=False)
    term = Column(String(160), nullable=False)
    meaning = Column(Text, nullable=False)
    definition = Column(Text, nullable=False)
    example = Column(Text, nullable=False)


class SavedWord(Base):
    __tablename__ = "saved_words"

    user_id = Column(Integer, ForeignKey("users.id"), primary_key=True)
    word_id = Column(String(80), ForeignKey("vocabulary_words.id"), primary_key=True)
    saved_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())
