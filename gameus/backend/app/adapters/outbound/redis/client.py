"""Cliente Redis compartido por los adaptadores."""
from redis import Redis

from app.configs.settings import REDIS_URL

redis_client = Redis.from_url(REDIS_URL, socket_connect_timeout=2, socket_timeout=2)
