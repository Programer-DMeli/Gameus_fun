"""Un intento tiene una única respuesta definitiva."""
from dataclasses import dataclass
from datetime import datetime

from app.domain.riddles.errors import AttemptAlreadyCompleted, AttemptForbidden
from app.domain.riddles.riddle import Riddle


@dataclass
class Attempt:
    id: str
    riddle_id: str
    user_id: int | None
    started_at: datetime
    selected_option_id: str | None = None
    is_correct: bool | None = None
    completed_at: datetime | None = None

    @property
    def completed(self) -> bool:
        return self.completed_at is not None

    @property
    def elapsed_seconds(self) -> int | None:
        if self.completed_at is None:
            return None
        return max(0, int((self.completed_at - self.started_at).total_seconds()))

    def authorize(self, user_id: int | None):
        if self.user_id is not None and self.user_id != user_id:
            raise AttemptForbidden()

    def answer(self, riddle: Riddle, option_id: str, now: datetime):
        if self.completed:
            if self.selected_option_id != option_id:
                raise AttemptAlreadyCompleted()
            return

        self.is_correct = riddle.evaluate(option_id)
        self.selected_option_id = option_id
        self.completed_at = now
