"""Registro de resultados derivados exclusivamente de partidas completadas."""
from datetime import datetime, timezone

from app.application.ports.memory import ResultRepository
from app.application.use_cases.memory import MemoryGames
from app.domain.memory.errors import GameNotCompleted, SessionForbidden
from app.domain.memory.result import Result


class MemoryScores:
    def __init__(self, games: MemoryGames, results: ResultRepository):
        self.games = games
        self.results = results

    def record(self, session_id: str, user: str, user_id: int | None = None) -> Result:
        existing = self.results.find(session_id)
        if existing is None:
            game = self.games.get_status(session_id, user_id)
            if not game.completed:
                raise GameNotCompleted()
            existing = self.results.save_once(Result(
                session_id=game.session_id,
                category=game.category,
                user=user.strip() or "Anónimo",
                moves=game.moves,
                time_seconds=game.elapsed_seconds(self.games.clock()),
                user_id=game.user_id,
                mode=game.mode,
                word_ids=game.matched_word_ids,
                completed_at=datetime.fromtimestamp(game.finished_at, timezone.utc),
            ))
        if existing.user_id is not None and existing.user_id != user_id:
            raise SessionForbidden()
        return existing

    def leaderboard(self, category: str) -> list[Result]:
        return self.results.leaderboard(category.lower())
