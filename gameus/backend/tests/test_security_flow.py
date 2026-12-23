"""Comprobaciones de seguridad del MVP con Redis y PostgreSQL reales."""
import json
import unittest
import urllib.error
import urllib.request
import uuid
from datetime import date, datetime, timedelta, timezone

from sqlalchemy import text

from app.adapters.outbound.postgres.migrations import v005_hash_legacy_passwords
from app.adapters.outbound.postgres.pilot_metrics import QUERY
from app.adapters.outbound.security.passwords import verify_password
from app.auth import create_access_token
from app.db import engine
from app.models.score import Score
from app.models.user import User
from app.models.riddle import RiddleAttempt


BASE_URL = "http://127.0.0.1:8000/api"


def call(path, data=None, token=None):
    headers = {"Content-Type": "application/json"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    body = json.dumps(data).encode() if data is not None else None
    request = urllib.request.Request(BASE_URL + path, data=body, headers=headers)
    try:
        with urllib.request.urlopen(request, timeout=10) as response:
            return response.status, json.load(response), response.headers
    except urllib.error.HTTPError as error:
        return error.code, json.load(error), error.headers


class SecurityFlowTest(unittest.TestCase):
    def test_registration_validation_and_session_headers(self):
        ident = uuid.uuid4().hex
        credentials = {"email": f"{ident}@example.invalid", "username": f"security-{ident}", "password": "short"}
        self.assertEqual(call("/auth/register", credentials)[0], 400)
        credentials["password"] = "sensitive-test-" + "a" * 1024
        status, error, _ = call("/auth/register", credentials)
        self.assertEqual(status, 422)
        self.assertNotIn(credentials["password"], json.dumps(error))
        credentials["password"] = ident
        status, body, headers = call("/auth/register", credentials)
        self.assertEqual(status, 200)
        self.assertEqual(headers["Cache-Control"], "no-store")
        token = body["access_token"]
        status, _, headers = call("/progress/me", token=token)
        self.assertEqual(status, 200)
        self.assertEqual(headers["Cache-Control"], "no-store")
        self.assertEqual(call("/progress/me")[0], 401)
        self.assertEqual(call("/progress/me", token=token + "invalid")[0], 401)
        expired = create_access_token({"sub": credentials["email"]}, timedelta(seconds=-1))
        self.assertEqual(call("/progress/me", token=expired)[0], 401)

    def test_login_throttle(self):
        email = f"{uuid.uuid4().hex}@example.invalid"
        for _ in range(10):
            self.assertEqual(call("/auth/login", {"email": email, "password": "wrong"})[0], 401)
        status, _, headers = call("/auth/login", {"email": email.upper(), "password": "wrong"})
        self.assertEqual(status, 429)
        self.assertGreater(int(headers["Retry-After"]), 0)
        self.assertEqual(call("/auth/login", {"email": f"{uuid.uuid4().hex}@example.invalid", "password": "wrong"})[0], 401)

    def test_legacy_password_migration_is_repeatable(self):
        ident = uuid.uuid4().hex
        old_password = "pbkdf2Xsha256$older-secret"
        with engine.connect() as connection:
            with connection.begin() as transaction:
                user_id = connection.execute(text(
                    "INSERT INTO users (email, username, hashed_password, is_active) "
                    "VALUES (:email, :name, :password, 1) RETURNING id"
                ), {"email": f"{ident}@example.invalid", "name": ident, "password": old_password}).scalar_one()
                v005_hash_legacy_passwords.upgrade(connection)
                query = text("SELECT hashed_password FROM users WHERE id = :id")
                hashed = connection.execute(query, {"id": user_id}).scalar_one()
                self.assertTrue(verify_password(old_password, hashed))
                self.assertNotEqual(hashed, old_password)
                v005_hash_legacy_passwords.upgrade(connection)
                self.assertEqual(connection.execute(query, {"id": user_id}).scalar_one(), hashed)
                transaction.rollback()

    def test_aggregate_pilot_without_identifiers(self):
        first_day = datetime(2099, 1, 1, 12, tzinfo=timezone.utc)
        second_day = datetime(2099, 1, 2, 12, tzinfo=timezone.utc)
        code = uuid.uuid4().hex[:12]
        with engine.connect() as connection:
            with connection.begin() as transaction:
                user_ids = []
                for name, email in (
                    (f"piloto-{code}", f"piloto-{code}@piloto.example.invalid"),
                    (f"test-{code}", f"test-{code}@example.invalid"),
                ):
                    user_ids.append(connection.execute(User.__table__.insert().values(
                        username=name, email=email, hashed_password="test-only", is_active=1,
                        created_at=first_day.replace(tzinfo=None),
                    ).returning(User.id)).scalar_one())
                for user_id in user_ids:
                    connection.execute(Score.__table__.insert().values(
                        session_id=str(uuid.uuid4()), category="animales", user="test", user_id=user_id,
                        moves=6, time_seconds=12, mode="memory", word_ids=[], completed_at=first_day,
                    ))
                connection.execute(RiddleAttempt.__table__.insert().values(
                    id=str(uuid.uuid4()), riddle_id="biblioteca-silenciosa", user_id=user_ids[0],
                    started_at=second_day, completed_at=second_day, is_correct=True, selected_option_id="b",
                ))
                metrics = dict(connection.execute(text(QUERY), {
                    "start": date(2099, 1, 1), "end": date(2099, 1, 3),
                }).mappings().one())
                self.assertEqual(metrics, {
                    "participants": 1, "active_participants": 1, "returning_participants": 1,
                    "memory_games": 1, "vocabulary_games": 0, "riddles_answered": 1, "riddles_correct": 1,
                })
                transaction.rollback()


if __name__ == "__main__":
    unittest.main(verbosity=2)
