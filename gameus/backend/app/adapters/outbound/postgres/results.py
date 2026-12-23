"""Adaptador SQLAlchemy de los resultados de memoria."""
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.domain.memory.result import Result
from app.models.score import Score


class PostgresResults:
    def __init__(self, db: Session):
        self.db = db

    @staticmethod
    def to_result(score: Score) -> Result:
        return Result(id=score.id, session_id=score.session_id, category=score.category,
                      user=score.user, moves=score.moves, time_seconds=score.time_seconds,
                      user_id=score.user_id, mode=score.mode, word_ids=tuple(score.word_ids),
                      completed_at=score.completed_at)

    def find(self, session_id: str) -> Result | None:
        score = self.db.query(Score).filter_by(session_id=session_id).first()
        return self.to_result(score) if score is not None else None

    def save_once(self, result: Result) -> Result:
        score = Score(session_id=result.session_id, category=result.category,
                      user=result.user, moves=result.moves, time_seconds=result.time_seconds,
                      user_id=result.user_id, mode=result.mode, word_ids=list(result.word_ids),
                      completed_at=result.completed_at)
        self.db.add(score)
        try:
            self.db.commit()
        except IntegrityError:
            self.db.rollback()
            existing = self.find(result.session_id)
            if existing is None:
                raise
            return existing
        return self.to_result(score)

    def leaderboard(self, category: str) -> list[Result]:
        scores = (self.db.query(Score).filter_by(category=category, mode="memory")
                  .order_by(Score.moves, Score.time_seconds, Score.id).limit(20).all())
        return [self.to_result(score) for score in scores]
