"""Casos de uso del catálogo y la resolución de acertijos."""
import uuid
from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime, timezone

from app.application.ports.riddles import AttemptRepository, RiddleRepository
from app.domain.riddles.attempt import Attempt
from app.domain.riddles.errors import AttemptNotFound, RiddleNotFound
from app.domain.riddles.riddle import Difficulty, Riddle, Topic


@dataclass(frozen=True)
class RiddleSession:
    riddle: Riddle
    attempt: Attempt


class RiddleGames:
    def __init__(
        self, catalog: RiddleRepository, attempts: AttemptRepository,
        clock: Callable[[], datetime] = lambda: datetime.now(timezone.utc),
    ):
        self.catalog = catalog
        self.attempts = attempts
        self.clock = clock

    def list_riddles(self, topic: Topic | None = None, difficulty: Difficulty | None = None) -> list[Riddle]:
        return self.catalog.list(topic, difficulty)

    def _find_riddle(self, riddle_id: str) -> Riddle:
        riddle = self.catalog.find(riddle_id)
        if riddle is None:
            raise RiddleNotFound()
        return riddle

    def start(self, riddle_id: str, user_id: int | None = None) -> RiddleSession:
        riddle = self._find_riddle(riddle_id)
        attempt = Attempt(str(uuid.uuid4()), riddle.id, user_id, self.clock())
        self.attempts.create(attempt)
        return RiddleSession(riddle, attempt)

    def status(self, attempt_id: str, user_id: int | None = None) -> RiddleSession:
        attempt = self.attempts.find(attempt_id)
        if attempt is None:
            raise AttemptNotFound()
        attempt.authorize(user_id)
        return RiddleSession(self._find_riddle(attempt.riddle_id), attempt)

    def answer(self, attempt_id: str, option_id: str, user_id: int | None = None) -> RiddleSession:
        def record(attempt: Attempt):
            attempt.authorize(user_id)
            riddle = self._find_riddle(attempt.riddle_id)
            attempt.answer(riddle, option_id, self.clock())

        attempt = self.attempts.update(attempt_id, record)
        return RiddleSession(self._find_riddle(attempt.riddle_id), attempt)
