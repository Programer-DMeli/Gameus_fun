"""Lectura del historial real de una cuenta desde PostgreSQL."""
from sqlalchemy import and_
from sqlalchemy.orm import Session

from app.adapters.outbound.postgres.vocabulary import to_word
from app.domain.progress.report import Activity
from app.domain.vocabulary.word import Word
from app.models.riddle import RiddleAttempt, RiddleContent
from app.models.score import Score
from app.models.vocabulary import VocabularyCollection, VocabularyWord


MEMORY_TITLES = {
    "animales": "Animales", "paises": "Países", "ingles": "Inglés",
    "figuras": "Figuras", "frutas": "Frutas",
}


class PostgresProgress:
    def __init__(self, db: Session):
        self.db = db

    def activities(self, user_id: int) -> list[Activity]:
        scores = (self.db.query(Score, VocabularyCollection.title)
                  .outerjoin(VocabularyCollection, and_(
                      Score.mode == "vocabulary", Score.category == VocabularyCollection.id,
                  ))
                  .filter(Score.user_id == user_id).all())
        activities = []
        for score, collection_title in scores:
            if score.mode == "vocabulary":
                title = "Repaso de mis palabras" if score.category == "saved" else collection_title or score.category
            else:
                title = MEMORY_TITLES.get(score.category, score.category.capitalize())
            activities.append(Activity(
                id=f"game:{score.id}", mode=score.mode, category=score.category, title=title,
                completed_at=score.completed_at, moves=score.moves, time_seconds=score.time_seconds,
                word_ids=tuple(score.word_ids),
            ))
        attempts = (self.db.query(RiddleAttempt, RiddleContent)
                    .join(RiddleContent, RiddleAttempt.riddle_id == RiddleContent.id)
                    .filter(RiddleAttempt.user_id == user_id, RiddleAttempt.completed_at.is_not(None)).all())
        activities.extend(Activity(
            id=f"riddle:{attempt.id}", mode="riddle", category=riddle.topic,
            title=riddle.title, completed_at=attempt.completed_at, is_correct=attempt.is_correct,
            time_seconds=max(0, int((attempt.completed_at - attempt.started_at).total_seconds())),
        ) for attempt, riddle in attempts)
        return activities

    def words(self, ids: set[str]) -> list[Word]:
        if not ids:
            return []
        rows = self.db.query(VocabularyWord).filter(VocabularyWord.id.in_(ids)).order_by(VocabularyWord.term, VocabularyWord.id).all()
        return [to_word(row) for row in rows]
