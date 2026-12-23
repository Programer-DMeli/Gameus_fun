"""Adaptador de autenticación JWT, compatible con los tokens anteriores."""
import math
import uuid
from datetime import datetime, timedelta, timezone

import jwt
from fastapi import Depends, HTTPException, Request, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.adapters.outbound.redis.client import redis_client
from app.adapters.outbound.security.passwords import hash_password, is_legacy_password, verify_password
from app.configs.settings import SECRET_KEY, ALGORITHM, ACCESS_TOKEN_EXPIRE_MINUTES
from app.db import get_db
from app.models.user import User

optional_security = HTTPBearer(auto_error=False)


class TokenData:
    def __init__(self, sub: str, exp: datetime, iat: datetime, jti: str, user_id: int | None = None):
        self.sub = sub
        self.exp = exp
        self.iat = iat
        self.jti = jti
        self.user_id = user_id


def create_access_token(data: dict, expires_delta: timedelta | None = None):
    now = datetime.now(timezone.utc)
    to_encode = data.copy()
    to_encode.update({
        "exp": now + (expires_delta if expires_delta is not None else timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)),
        "iat": now,
        "jti": str(uuid.uuid4()),
    })
    return jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)


def create_user_token(user_id: int) -> str:
    return create_access_token({"sub": str(user_id), "subject_type": "user_id"})


def unauthorized(detail="Token inválido"):
    return HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail=detail,
                         headers={"WWW-Authenticate": "Bearer"})


def decode_token(token: str) -> TokenData:
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM],
                             options={"require": ["sub", "exp", "iat", "jti"]})
        user_id = None
        if payload.get("subject_type") == "user_id":
            user_id = int(payload["sub"])
            if user_id <= 0 or str(user_id) != payload["sub"]:
                raise ValueError("Invalid subject")
        return TokenData(
            sub=payload["sub"],
            exp=datetime.fromtimestamp(payload["exp"], timezone.utc),
            iat=datetime.fromtimestamp(payload["iat"], timezone.utc),
            jti=payload["jti"],
            user_id=user_id,
        )
    except jwt.ExpiredSignatureError:
        raise unauthorized("El token ha expirado")
    except (jwt.InvalidTokenError, ValueError, TypeError, OverflowError):
        raise unauthorized()


def revoke_access_token(token: str):
    data = decode_token(token)
    ttl = max(1, math.ceil((data.exp - datetime.now(timezone.utc)).total_seconds()))
    redis_client.set(f"gameus:auth:revoked:{data.jti}", "1", ex=ttl)


def get_token_from_request(credentials: HTTPAuthorizationCredentials | None = Depends(optional_security)) -> str:
    if credentials is None:
        raise unauthorized()
    return credentials.credentials


def find_token_user(token: str, db: Session) -> User:
    token_data = decode_token(token)
    if redis_client.exists(f"gameus:auth:revoked:{token_data.jti}"):
        raise unauthorized("La sesión ha finalizado")
    if token_data.user_id is not None:
        user = db.get(User, token_data.user_id)
    else:
        # Los JWT emitidos antes del hito 5 identificaban la cuenta por correo.
        user = db.query(User).filter_by(email=token_data.sub).first()
    if user is None or not user.is_active:
        raise unauthorized()
    return user


def get_optional_user(
    request: Request,
    credentials: HTTPAuthorizationCredentials | None = Depends(optional_security),
    db: Session = Depends(get_db),
) -> User | None:
    if credentials is None:
        if request.headers.get("Authorization") is not None:
            raise unauthorized()
        return None
    return find_token_user(credentials.credentials, db)


def get_required_user(user: User | None = Depends(get_optional_user)) -> User:
    if user is None:
        raise unauthorized("Inicia sesión para acceder a tu cuenta")
    return user
