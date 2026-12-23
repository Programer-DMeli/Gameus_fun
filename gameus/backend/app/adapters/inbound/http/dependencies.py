"""Composición de los puertos de memoria para las solicitudes HTTP."""
from fastapi import Depends
from redis import Redis
from sqlalchemy.orm import Session

from app.adapters.outbound.postgres.results import PostgresResults
from app.adapters.outbound.redis.sessions import RedisSessions
from app.application.use_cases.memory import MemoryGames
from app.application.use_cases.scores import MemoryScores
from app.configs.settings import REDIS_URL
from app.db import get_db

redis_client = Redis.from_url(REDIS_URL, socket_connect_timeout=2, socket_timeout=2)


def get_memory_games() -> MemoryGames:
    return MemoryGames(RedisSessions(redis_client))


def get_memory_scores(
    games: MemoryGames = Depends(get_memory_games),
    db: Session = Depends(get_db),
) -> MemoryScores:
    return MemoryScores(games, PostgresResults(db))
