"""Puertos de salida para contenido e intentos de acertijos."""
from collections.abc import Callable
from typing import Protocol

from app.domain.riddles.attempt import Attempt
from app.domain.riddles.riddle import Difficulty, Riddle, Topic


class RiddleRepository(Protocol):
    def list(self, topic: Topic | None = None, difficulty: Difficulty | None = None) -> list[Riddle]: ...

    def find(self, riddle_id: str) -> Riddle | None: ...


class AttemptRepository(Protocol):
    def create(self, attempt: Attempt) -> None: ...

    def find(self, attempt_id: str) -> Attempt | None: ...

    def update(self, attempt_id: str, operation: Callable[[Attempt], None]) -> Attempt:
        """Ejecutar la operación de forma atómica y devolver el intento persistido."""
        ...
