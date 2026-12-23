"""Pruebas integradas de la API y PostgreSQL reales (crean datos de prueba).

Desde gameus:
Get-Content -Raw backend/tests/test_riddle_flow.py | docker compose exec -T backend python -
"""
import json
import unittest
import urllib.error
import urllib.request
import uuid
from concurrent.futures import ThreadPoolExecutor

from app.db import SessionLocal
from app.models.riddle import RiddleAttempt, RiddleContent
from app.models.user import User

BASE_URL = "http://127.0.0.1:8000/api"


def request(path, data=None, token=None):
    headers = {"Content-Type": "application/json"}
    if token:
        headers["Authorization"] = "Bearer " + token
    body = json.dumps(data).encode() if data is not None else None
    req = urllib.request.Request(BASE_URL + path, data=body, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=15) as response:
            return response.status, json.load(response)
    except urllib.error.HTTPError as error:
        return error.code, json.load(error)


class RiddleFlowTest(unittest.TestCase):
    def call(self, path, data=None, token=None, status=200):
        code, response = request(path, data, token)
        self.assertEqual(code, status, response)
        return response

    def start(self, riddle="biblioteca-silenciosa", token=None):
        return self.call("/riddles/start", {"riddle_id": riddle}, token)

    def answer(self, attempt_id, option_id, token=None, status=200):
        return self.call("/riddles/answer", {"attempt_id": attempt_id, "option_id": option_id}, token, status)

    def test_catalog_and_no_solution_until_answer(self):
        catalog = self.call("/riddles")
        self.assertEqual(len(catalog), 12)
        self.assertTrue(all(set(item) == {"id", "title", "topic", "difficulty"} for item in catalog))
        filtered = self.call("/riddles?topic=deduccion&difficulty=intermedio")
        self.assertEqual(len(filtered), 2)
        self.call("/riddles?topic=desconocido", status=422)

        for riddle in catalog:
            with self.subTest(riddle=riddle["id"]):
                attempt = self.start(riddle["id"])
                self.assertIsNone(attempt["result"])
                self.assertFalse(attempt["completed"])
                self.assertEqual(set(attempt["riddle"]), {"id", "title", "topic", "difficulty", "question", "choices"})
                self.assertTrue(all(set(choice) == {"id", "text"} for choice in attempt["riddle"]["choices"]))
                self.assertEqual(self.call(f"/riddles/status/{attempt['attempt_id']}"), attempt)
                result = self.answer(attempt["attempt_id"], attempt["riddle"]["choices"][0]["id"])
                self.assertTrue(result["completed"])
                self.assertTrue(result["result"]["explanation"])
                self.assertIn(result["result"]["correct_option_id"], [choice["id"] for choice in attempt["riddle"]["choices"]])
                self.assertEqual(result["result"]["is_correct"], result["result"]["selected_option_id"] == result["result"]["correct_option_id"])
                self.assertEqual(self.call(f"/riddles/status/{attempt['attempt_id']}"), result)
        with SessionLocal() as db:
            self.assertEqual(db.query(RiddleContent).count(), 12)

    def test_invalid_and_concurrent_answers(self):
        self.call("/riddles/start", {"riddle_id": "no-existe"}, status=404)
        self.call("/riddles/start", {"riddle_id": "biblioteca-silenciosa", "user_id": 1}, status=422)
        self.call(f"/riddles/status/{uuid.uuid4()}", status=404)
        attempt = self.start()
        attempt_id = attempt["attempt_id"]
        self.answer(attempt_id, "unknown", status=400)
        self.assertFalse(self.call(f"/riddles/status/{attempt_id}")["completed"])
        payload = {"attempt_id": attempt_id, "option_id": "b"}
        with ThreadPoolExecutor(max_workers=5) as executor:
            responses = list(executor.map(lambda _: request("/riddles/answer", payload), range(5)))
        self.assertTrue(all(code == 200 for code, _ in responses))
        self.assertTrue(all(value == responses[0][1] for _, value in responses))
        self.assertTrue(responses[0][1]["result"]["is_correct"])
        self.answer(attempt_id, "a", status=409)
        with SessionLocal() as db:
            persisted = db.query(RiddleAttempt).filter_by(id=attempt_id).one()
            self.assertTrue(persisted.is_correct)
            self.assertEqual(persisted.selected_option_id, "b")
            self.assertIsNotNone(persisted.completed_at)

        attempt_id = self.start()["attempt_id"]
        with ThreadPoolExecutor(max_workers=2) as executor:
            answers = list(executor.map(lambda option: request("/riddles/answer", {
                "attempt_id": attempt_id, "option_id": option,
            }), ("a", "b")))
        self.assertEqual(sorted(code for code, _ in answers), [200, 409])
        winner = next(value for code, value in answers if code == 200)
        self.assertEqual(self.call(f"/riddles/status/{attempt_id}"), winner)
        with SessionLocal() as db:
            persisted = db.query(RiddleAttempt).filter_by(id=attempt_id).one()
            self.assertEqual(persisted.selected_option_id, winner["result"]["selected_option_id"])

    def test_authenticated_attempt_ownership(self):
        identity = uuid.uuid4().hex
        email = f"{identity}@example.invalid"
        owner = self.call("/auth/register", {
            "email": email, "username": f"riddle-{identity}", "password": identity,
        })["access_token"]
        other_identity = uuid.uuid4().hex
        other = self.call("/auth/register", {
            "email": f"{other_identity}@example.invalid", "username": f"riddle-{other_identity}",
            "password": other_identity,
        })["access_token"]
        attempt_id = self.start(token=owner)["attempt_id"]
        for token in (None, other):
            self.call(f"/riddles/status/{attempt_id}", token=token, status=403)
            self.answer(attempt_id, "a", token, status=403)
        result = self.answer(attempt_id, "a", owner)
        self.assertFalse(result["result"]["is_correct"])
        self.assertEqual(result["result"]["correct_option_id"], "b")
        self.call(f"/riddles/status/{attempt_id}", token=other, status=403)
        self.assertEqual(self.answer(attempt_id, "a", owner), result)
        with SessionLocal() as db:
            user = db.query(User).filter_by(email=email).one()
            attempt = db.query(RiddleAttempt).filter_by(id=attempt_id).one()
            self.assertEqual(attempt.user_id, user.id)


if __name__ == "__main__":
    unittest.main(verbosity=2)
