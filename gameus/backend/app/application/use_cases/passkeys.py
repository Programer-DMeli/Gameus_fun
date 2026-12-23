"""Administración de credenciales públicas con reautenticación y desafíos de un uso."""
import secrets
import uuid
from datetime import datetime, timezone

from app.application.ports.passkeys import ChallengeRepository, PasskeyRepository, PasskeyVerifier
from app.application.use_cases.accounts import Accounts
from app.domain.accounts.errors import InvalidAccount, PasskeyChallengeInvalid
from app.domain.accounts.passkey import Passkey, RegistrationChallenge


class Passkeys:
    def __init__(self, accounts: Accounts, credentials: PasskeyRepository,
                 challenges: ChallengeRepository, verifier: PasskeyVerifier):
        self.accounts = accounts
        self.credentials = credentials
        self.challenges = challenges
        self.verifier = verifier

    def list(self, user_id: int) -> list[Passkey]:
        return self.credentials.list(user_id)

    def begin(self, user_id: int, session_id: str, name: str, password: str) -> tuple[str, dict]:
        account = self.accounts.confirm_password(user_id, password)
        name = name.strip()
        if not name:
            raise InvalidAccount()
        challenge = RegistrationChallenge(secrets.token_bytes(32), name)
        registration_id = str(uuid.uuid4())
        excluded = [key.credential_id for key in self.credentials.list(user_id) if key.revoked_at is None]
        options = self.verifier.options(account, challenge.value, excluded)
        self.challenges.create(user_id, session_id, registration_id, challenge)
        return registration_id, options

    def finish(self, user_id: int, session_id: str, registration_id: str, credential: dict) -> Passkey:
        challenge = self.challenges.consume(user_id, session_id, registration_id)
        if challenge is None:
            raise PasskeyChallengeInvalid()
        verified = self.verifier.verify(credential, challenge.value)
        return self.credentials.save(Passkey(
            id=str(uuid.uuid4()), user_id=user_id, name=challenge.name,
            credential_id=verified.credential_id, public_key=verified.public_key,
            sign_count=verified.sign_count, created_at=datetime.now(timezone.utc),
        ))

    def revoke(self, user_id: int, id: str, password: str) -> Passkey:
        self.accounts.confirm_password(user_id, password)
        return self.credentials.revoke(user_id, id, datetime.now(timezone.utc))
