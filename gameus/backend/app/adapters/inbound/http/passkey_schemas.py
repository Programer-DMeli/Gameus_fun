from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from app.domain.accounts.passkey import Passkey


class ConfirmPassword(BaseModel):
    model_config = ConfigDict(extra="forbid")
    password: str = Field(min_length=1, max_length=1024)


class RegisterPasskey(ConfirmPassword):
    name: str = Field(min_length=1, max_length=80)


class RegistrationOptionsResponse(BaseModel):
    registration_id: str
    public_key: dict


class AuthenticatorResponse(BaseModel):
    clientDataJSON: str = Field(min_length=1, max_length=8192)
    attestationObject: str = Field(min_length=1, max_length=200_000)
    transports: list[str] | None = Field(default=None, max_length=10)


class RegistrationCredential(BaseModel):
    id: str = Field(min_length=1, max_length=4096)
    rawId: str = Field(min_length=1, max_length=4096)
    type: Literal["public-key"]
    response: AuthenticatorResponse
    authenticatorAttachment: str | None = None


class VerifyPasskey(BaseModel):
    model_config = ConfigDict(extra="forbid")
    registration_id: UUID
    credential: RegistrationCredential


class PasskeyResponse(BaseModel):
    id: str
    name: str
    created_at: datetime
    revoked_at: datetime | None

    @classmethod
    def from_passkey(cls, key: Passkey):
        return cls(id=key.id, name=key.name, created_at=key.created_at, revoked_at=key.revoked_at)
