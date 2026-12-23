"""Operaciones de inicio, comparación y reanudación de partidas."""
import time
import uuid
from collections.abc import Callable

from app.application.ports.memory import SessionRepository
from app.domain.memory.catalog import CATEGORIES
from app.domain.memory.errors import InvalidCategory
from app.domain.memory.game import Game, Pair


class MemoryGames:
    def __init__(self, sessions: SessionRepository, clock: Callable[[], float] = time.time):
        self.sessions = sessions
        self.clock = clock

    def start_game(self, category: str, user_id: int | None = None) -> Game:
        category = category.strip().lower()
        if category not in CATEGORIES:
            raise InvalidCategory()
        game = Game.start(str(uuid.uuid4()), category, CATEGORIES[category], self.clock(), user_id)
        self.sessions.create(game)
        return game

    def start_vocabulary(self, category: str, pairs: list[Pair], user_id: int | None = None) -> Game:
        game = Game.start_pairs(str(uuid.uuid4()), category, pairs, self.clock(), user_id, mode="vocabulary")
        self.sessions.create(game)
        return game

    def flip_card(self, session_id: str, index: int, user_id: int | None = None) -> Game:
        def flip(game: Game):
            game.authorize(user_id)
            game.flip(index, self.clock())

        return self.sessions.update(session_id, flip)

    def get_status(self, session_id: str, user_id: int | None = None) -> Game:
        def resume(game: Game):
            game.authorize(user_id)
            game.hide_expired_cards(self.clock())

        return self.sessions.update(session_id, resume)
