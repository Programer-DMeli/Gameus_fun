"""Adaptadores SQLAlchemy de contenido y resolución de acertijos."""
from collections.abc import Callable

from sqlalchemy.orm import Session

from app.domain.riddles.attempt import Attempt
from app.domain.riddles.errors import AttemptNotFound
from app.domain.riddles.riddle import Choice, Difficulty, Riddle, Topic
from app.models.riddle import RiddleAttempt, RiddleContent


class PostgresRiddles:
    def __init__(self, db: Session):
        self.db = db

    @staticmethod
    def to_domain(row: RiddleContent) -> Riddle:
        return Riddle(
            id=row.id, title=row.title, topic=Topic(row.topic),
            difficulty=Difficulty(row.difficulty), question=row.question,
            choices=tuple(Choice(**choice) for choice in row.choices),
            correct_option_id=row.correct_option_id, explanation=row.explanation,
        )

    def list(self, topic: Topic | None = None, difficulty: Difficulty | None = None) -> list[Riddle]:
        query = self.db.query(RiddleContent)
        if topic is not None:
            query = query.filter_by(topic=topic.value)
        if difficulty is not None:
            query = query.filter_by(difficulty=difficulty.value)
        rows = query.order_by(RiddleContent.topic, RiddleContent.difficulty, RiddleContent.id).all()
        return [self.to_domain(row) for row in rows]

    def find(self, riddle_id: str) -> Riddle | None:
        row = self.db.get(RiddleContent, riddle_id)
        return self.to_domain(row) if row is not None else None


class PostgresAttempts:
    def __init__(self, db: Session):
        self.db = db

    @staticmethod
    def to_domain(row: RiddleAttempt) -> Attempt:
        return Attempt(
            id=row.id, riddle_id=row.riddle_id, user_id=row.user_id,
            started_at=row.started_at, completed_at=row.completed_at,
            selected_option_id=row.selected_option_id, is_correct=row.is_correct,
        )

    def create(self, attempt: Attempt) -> None:
        row = RiddleAttempt(id=attempt.id, riddle_id=attempt.riddle_id,
                            user_id=attempt.user_id, started_at=attempt.started_at)
        self.db.add(row)
        self.db.commit()

    def find(self, attempt_id: str) -> Attempt | None:
        row = self.db.get(RiddleAttempt, attempt_id)
        return self.to_domain(row) if row is not None else None

    def update(self, attempt_id: str, operation: Callable[[Attempt], None]) -> Attempt:
        # El bloqueo por fila serializa las respuestas a un mismo intento en PostgreSQL.
        try:
            row = (self.db.query(RiddleAttempt).filter_by(id=attempt_id)
                   .populate_existing().with_for_update().one_or_none())
            if row is None:
                raise AttemptNotFound()
            attempt = self.to_domain(row)
            operation(attempt)
            row.selected_option_id = attempt.selected_option_id
            row.is_correct = attempt.is_correct
            row.completed_at = attempt.completed_at
            self.db.commit()
            return attempt
        except Exception:
            self.db.rollback()
            raise
