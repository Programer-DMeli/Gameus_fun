"""Credenciales WebAuthn verificadas, vinculadas a la cuenta."""
from sqlalchemy import BigInteger, Column, DateTime, ForeignKey, Integer, LargeBinary, String

from app.db import Base


class PasskeyCredential(Base):
    __tablename__ = "passkey_credentials"

    id = Column(String(36), primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id"), index=True, nullable=False)
    name = Column(String(80), nullable=False)
    credential_id = Column(LargeBinary, unique=True, nullable=False)
    public_key = Column(LargeBinary, nullable=False)
    sign_count = Column(BigInteger, nullable=False)
    created_at = Column(DateTime(timezone=True), nullable=False)
    revoked_at = Column(DateTime(timezone=True), nullable=True)
