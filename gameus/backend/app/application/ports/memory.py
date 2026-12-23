"""Contratos de persistencia que requieren los casos de uso."""
from collections.abc import Callable
from typing import Protocol

from app.domain.memory.game import Game
from app.domain.memory.result import Result


class SessionRepository(Protocol):
    def create(self, game: Game) -> None: ...

    def update(self, session_id: str, operation: Callable[[Game], None]) -> Game:
        """Aplicar una operación atómica, reintentable ante escritura concurrente."""
        ...


class ResultRepository(Protocol):
    def find(self, session_id: str) -> Result | None: ...

    def save_once(self, result: Result) -> Result:
        """Insertar o devolver el resultado previamente registrado."""
        ...

    def leaderboard(self, category: str) -> list[Result]: ...
