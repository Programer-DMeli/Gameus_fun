from dataclasses import dataclass
from datetime import datetime


@dataclass(frozen=True)
class Passkey:
    id: str
    user_id: int
    name: str
    credential_id: bytes
    public_key: bytes
    sign_count: int
    created_at: datetime
    revoked_at: datetime | None = None


@dataclass(frozen=True)
class RegistrationChallenge:
    value: bytes
    name: str


@dataclass(frozen=True)
class VerifiedCredential:
    credential_id: bytes
    public_key: bytes
    sign_count: int
