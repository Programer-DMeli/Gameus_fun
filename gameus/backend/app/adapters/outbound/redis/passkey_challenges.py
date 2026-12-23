import base64
import json

from redis import Redis

from app.domain.accounts.errors import PasskeyConflict
from app.domain.accounts.passkey import RegistrationChallenge


CHALLENGE_TTL = 300


class RedisPasskeyChallenges:
    def __init__(self, client: Redis):
        self.client = client

    @staticmethod
    def key(user_id: int, session_id: str, registration_id: str) -> str:
        return f"gameus:passkey:registration:{user_id}:{session_id}:{registration_id}"

    def create(self, user_id: int, session_id: str, registration_id: str, challenge: RegistrationChallenge):
        value = json.dumps({"challenge": base64.b64encode(challenge.value).decode(), "name": challenge.name})
        created = self.client.set(self.key(user_id, session_id, registration_id), value, ex=CHALLENGE_TTL, nx=True)
        if not created:
            raise PasskeyConflict()

    def consume(self, user_id: int, session_id: str, registration_id: str) -> RegistrationChallenge | None:
        data = self.client.getdel(self.key(user_id, session_id, registration_id))
        if data is None:
            return None
        stored = json.loads(data)
        return RegistrationChallenge(base64.b64decode(stored["challenge"], validate=True), stored["name"])
