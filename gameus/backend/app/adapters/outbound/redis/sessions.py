"""Persistencia de partidas compatible con las sesiones existentes en Redis."""
import json
from dataclasses import asdict

from redis import Redis, WatchError

from app.domain.memory.errors import SessionConflict, SessionNotFound
from app.domain.memory.game import Card, Game


SESSION_TTL = 24 * 60 * 60


class RedisSessions:
    def __init__(self, client: Redis):
        self.client = client

    @staticmethod
    def key(session_id: str) -> str:
        return f"gameus:session:{session_id}"

    def create(self, game: Game):
        created = self.client.set(self.key(game.session_id), json.dumps(asdict(game)),
                                  ex=SESSION_TTL, nx=True)
        if not created:
            raise SessionConflict()

    def update(self, session_id, operation):
        key = self.key(session_id)
        for _ in range(8):
            with self.client.pipeline() as pipe:
                try:
                    pipe.watch(key)
                    data = pipe.get(key)
                    if data is None:
                        raise SessionNotFound()
                    state = json.loads(data)
                    state["cards"] = [Card(**card) for card in state["cards"]]
                    game = Game(**state)
                    original = asdict(game)
                    operation(game)
                    updated = asdict(game)
                    if updated != original:
                        pipe.multi()
                        pipe.set(key, json.dumps(updated), keepttl=True)
                        pipe.execute()
                    return game
                except WatchError:
                    continue
        raise SessionConflict()
