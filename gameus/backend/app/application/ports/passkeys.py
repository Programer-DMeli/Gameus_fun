from datetime import datetime
from typing import Protocol

from app.domain.accounts.account import Account
from app.domain.accounts.passkey import Passkey, RegistrationChallenge, VerifiedCredential


class PasskeyRepository(Protocol):
    def list(self, user_id: int) -> list[Passkey]: ...

    def save(self, passkey: Passkey) -> Passkey: ...

    def revoke(self, user_id: int, id: str, now: datetime) -> Passkey: ...


class ChallengeRepository(Protocol):
    def create(self, user_id: int, session_id: str, registration_id: str, challenge: RegistrationChallenge) -> None: ...

    def consume(self, user_id: int, session_id: str, registration_id: str) -> RegistrationChallenge | None: ...


class PasskeyVerifier(Protocol):
    def options(self, account: Account, challenge: bytes, excluded: list[bytes]) -> dict: ...

    def verify(self, credential: dict, challenge: bytes) -> VerifiedCredential: ...
