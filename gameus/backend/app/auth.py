"""Autenticación JWT y verificación de credenciales."""
import hashlib
import hmac
import secrets
import uuid
from datetime import datetime, timedelta, timezone

import jwt
from fastapi import Depends, HTTPException, Request, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.configs.settings import SECRET_KEY, ALGORITHM, ACCESS_TOKEN_EXPIRE_MINUTES
from app.db import get_db
from app.models.user import User

security = HTTPBearer()
optional_security = HTTPBearer(auto_error=False)
PASSWORD_SCHEME = "pbkdf2_sha256"
PASSWORD_ITERATIONS = 600_000


class TokenData:
    def __init__(self, sub: str, exp: datetime, iat: datetime, jti: str):
        self.sub = sub
        self.exp = exp
        self.iat = iat
        self.jti = jti


def hash_password(password: str) -> str:
    salt = secrets.token_bytes(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode(), salt, PASSWORD_ITERATIONS)
    return f"{PASSWORD_SCHEME}${PASSWORD_ITERATIONS}${salt.hex()}${digest.hex()}"


def is_legacy_password(stored: str) -> bool:
    return not stored.startswith(f"{PASSWORD_SCHEME}$")


def verify_password(password: str, stored: str) -> bool:
    if is_legacy_password(stored):
        # Compatibilidad con cuentas creadas antes de incorporar el hash.
        return hmac.compare_digest(password.encode(), stored.encode())
    try:
        _, iterations, salt, expected = stored.split("$")
        digest = hashlib.pbkdf2_hmac("sha256", password.encode(), bytes.fromhex(salt), int(iterations))
        return hmac.compare_digest(digest.hex(), expected)
    except ValueError:
        return False


def create_access_token(data: dict, expires_delta: timedelta | None = None):
    now = datetime.now(timezone.utc)
    to_encode = data.copy()
    to_encode.update({
        "exp": now + (expires_delta if expires_delta is not None else timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)),
        "iat": now,
        "jti": str(uuid.uuid4()),
    })
    return jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)


def unauthorized(detail="Token inválido"):
    return HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail=detail,
                         headers={"WWW-Authenticate": "Bearer"})


def decode_token(token: str) -> TokenData:
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM],
                             options={"require": ["sub", "exp", "iat", "jti"]})
        return TokenData(
            sub=payload["sub"],
            exp=datetime.fromtimestamp(payload["exp"], timezone.utc),
            iat=datetime.fromtimestamp(payload["iat"], timezone.utc),
            jti=payload["jti"],
        )
    except jwt.ExpiredSignatureError:
        raise unauthorized("El token ha expirado")
    except (jwt.InvalidTokenError, ValueError, TypeError, OverflowError):
        raise unauthorized()


def get_token_from_request(credentials: HTTPAuthorizationCredentials = Depends(security)) -> str:
    return credentials.credentials


def find_token_user(token: str, db: Session) -> User:
    token_data = decode_token(token)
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
