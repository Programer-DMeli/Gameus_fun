"""Límites temporales atómicos para operaciones de autenticación."""
import hashlib

from fastapi import HTTPException, Request

from app.adapters.outbound.redis.client import redis_client


WINDOW_SECONDS = 60
INCREMENT_WINDOW = """
local count = redis.call('INCR', KEYS[1])
if count == 1 then redis.call('EXPIRE', KEYS[1], ARGV[1]) end
return {count, redis.call('TTL', KEYS[1])}
"""


def limit_requests(operation: str, identity: str, maximum: int):
    digest = hashlib.sha256(identity.encode()).hexdigest()
    key = f"gameus:auth:limit:{operation}:{digest}"
    count, ttl = redis_client.eval(INCREMENT_WINDOW, 1, key, WINDOW_SECONDS)
    if count > maximum:
        raise HTTPException(429, "Demasiados intentos. Espera un minuto e inténtalo de nuevo.",
                            headers={"Retry-After": str(max(1, ttl))})


def limit_registration(request: Request):
    limit_requests("register", request.client.host, 30)


def limit_login(request: Request, email: str):
    limit_requests("login-ip", request.client.host, 60)
    limit_requests("login-email", email.strip().casefold(), 10)


def limit_confirmation(user_id: int):
    limit_requests("confirm-password", str(user_id), 10)
