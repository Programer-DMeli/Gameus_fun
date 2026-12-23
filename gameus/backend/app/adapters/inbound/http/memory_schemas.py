"""Contratos públicos de las rutas de memoria."""
from typing import Literal
from datetime import datetime

from pydantic import BaseModel, Field

from app.domain.memory.game import Game
from app.domain.memory.result import Result


class StartGameRequest(BaseModel):
    category: str
    mode: Literal["memory", "vocabulary"] = "memory"


class FlipRequest(BaseModel):
    session_id: str
    index: int


class CardResponse(BaseModel):
    id: int
    label: str | None
    flipped: bool
    matched: bool
    kind: str | None = None


class GameResponse(BaseModel):
    session_id: str
    category: str
    grid_size: int = 4
    cards: list[CardResponse]
    moves: int
    time_elapsed: int
    completed: bool
    hide_after_ms: int
    mode: str = "memory"
    matched_word_ids: list[str] = Field(default_factory=list)

    @classmethod
    def from_game(cls, game: Game, now: float):
        return cls(
            session_id=game.session_id,
            category=game.category,
            cards=[CardResponse(id=card.id, label=card.visible_label,
                                flipped=card.flipped, matched=card.matched,
                                kind=card.kind if card.visible_label is not None else None) for card in game.cards],
            moves=game.moves,
            time_elapsed=game.elapsed_seconds(now),
            completed=game.completed,
            hide_after_ms=game.hide_after_ms(now),
            mode=game.mode,
            matched_word_ids=list(game.matched_word_ids),
        )


class ScoreRequest(BaseModel):
    session_id: str
    user: str = Field(default="jugador1", min_length=1, max_length=80)


class ScoreResponse(BaseModel):
    id: int
    session_id: str
    category: str
    user: str
    moves: int
    score: int
    time_seconds: int
    mode: str = "memory"
    word_ids: list[str] = Field(default_factory=list)
    completed_at: datetime | None = None

    @classmethod
    def from_result(cls, result: Result):
        return cls(id=result.id, session_id=result.session_id, category=result.category,
                   user=result.user, moves=result.moves, score=result.moves,
                   time_seconds=result.time_seconds, mode=result.mode, word_ids=list(result.word_ids),
                   completed_at=result.completed_at)
