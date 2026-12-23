"""Contratos públicos de las rutas de memoria."""
from pydantic import BaseModel, Field

from app.domain.memory.game import Game
from app.domain.memory.result import Result


class StartGameRequest(BaseModel):
    category: str


class FlipRequest(BaseModel):
    session_id: str
    index: int


class CardResponse(BaseModel):
    id: int
    label: str | None
    flipped: bool
    matched: bool


class GameResponse(BaseModel):
    session_id: str
    category: str
    grid_size: int = 4
    cards: list[CardResponse]
    moves: int
    time_elapsed: int
    completed: bool
    hide_after_ms: int

    @classmethod
    def from_game(cls, game: Game, now: float):
        return cls(
            session_id=game.session_id,
            category=game.category,
            cards=[CardResponse(id=card.id, label=card.visible_label,
                                flipped=card.flipped, matched=card.matched) for card in game.cards],
            moves=game.moves,
            time_elapsed=game.elapsed_seconds(now),
            completed=game.completed,
            hide_after_ms=game.hide_after_ms(now),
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

    @classmethod
    def from_result(cls, result: Result):
        return cls(id=result.id, session_id=result.session_id, category=result.category,
                   user=result.user, moves=result.moves, score=result.moves,
                   time_seconds=result.time_seconds)
