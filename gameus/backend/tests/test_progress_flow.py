"""Pruebas de cuentas y progreso contra los servicios reales."""
import json
import unittest
import urllib.error
import urllib.request
import uuid
from concurrent.futures import ThreadPoolExecutor

from app.adapters.inbound.http.dependencies import redis_client
from app.auth import create_access_token, decode_token
from app.db import SessionLocal
from app.models.score import Score

BASE_URL = "http://127.0.0.1:8000/api"


def request(path, data=None, token=None):
    headers = {"Content-Type": "application/json"}
    if token:
        headers["Authorization"] = "Bearer " + token
    body = json.dumps(data).encode() if data is not None else None
    req = urllib.request.Request(BASE_URL + path, data=body, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=15) as response:
            return response.status, json.load(response) if response.status != 204 else None
    except urllib.error.HTTPError as error:
        return error.code, json.load(error)


class ProgressFlowTest(unittest.TestCase):
    def call(self, path, data=None, token=None, status=200):
        code, result = request(path, data, token)
        self.assertEqual(code, status, result)
        return result

    def register(self):
        identity = uuid.uuid4().hex
        email = f"{identity}@example.invalid"
        token = self.call("/auth/register", {
            "email": email, "username": f"progress-{identity}", "password": identity,
        })["access_token"]
        return token, email, identity

    def play(self, category, mode="memory", token=None):
        state = self.call("/game/start", {"category": category, "mode": mode}, token)
        session_id = state["session_id"]
        deck = json.loads(redis_client.get(f"gameus:session:{session_id}"))["cards"]
        pairs = {}
        for card in deck:
            pairs.setdefault(card["pair_id"], []).append(card["id"])
        for first, second in pairs.values():
            self.call("/game/flip", {"session_id": session_id, "index": first}, token)
            state = self.call("/game/flip", {"session_id": session_id, "index": second}, token)
        self.assertTrue(state["completed"])
        with ThreadPoolExecutor(max_workers=4) as executor:
            responses = list(executor.map(lambda _: request("/scores", {"session_id": session_id}, token), range(4)))
        self.assertTrue(all(code == 200 and result == responses[0][1] for code, result in responses))
        self.assertIsNotNone(responses[0][1]["completed_at"])
        return responses[0][1]

    def riddle(self, riddle_id, option, token):
        attempt = self.call("/riddles/start", {"riddle_id": riddle_id}, token)
        answer = {"attempt_id": attempt["attempt_id"], "option_id": option}
        result = self.call("/riddles/answer", answer, token)
        self.assertEqual(self.call("/riddles/answer", answer, token), result)
        return result

    def test_progress_isolated_and_legacy_dates(self):
        self.call("/progress/me", status=401)
        owner, _, _ = self.register()
        other, _, _ = self.register()
        empty = self.call("/progress/me", token=owner)
        self.assertEqual(empty["summary"]["total_activities"], 0)
        self.assertIsNone(empty["summary"]["riddle_accuracy"])
        owner_id = self.call("/auth/me", token=owner)["id"]
        self.assertEqual(decode_token(owner).user_id, owner_id)

        self.play("animales", token=owner)
        self.play("frutas")  # El invitado obtiene su resultado propio.
        self.call("/vocabulary/saved", {"word_id": "es-efimero"}, owner)
        self.play("saved", "vocabulary", owner)
        self.play("saved", "vocabulary", owner)
        self.riddle("biblioteca-silenciosa", "b", owner)
        self.riddle("escalera-numerica", "a", owner)
        self.call("/riddles/start", {"riddle_id": "orden-de-llegada"}, owner)
        self.riddle("biblioteca-silenciosa", "b", other)
        self.call("/vocabulary/saved", {"word_id": "es-sosiego"}, other)
        with SessionLocal() as db:
            db.add(Score(session_id=str(uuid.uuid4()), category="animales", user="legacy",
                         user_id=owner_id, moves=4, time_seconds=18, mode="memory", word_ids=[]))
            db.commit()

        report = self.call("/progress/me?limit=2", token=owner)
        summary = report["summary"]
        self.assertEqual(summary["memory_games"], 2)
        self.assertEqual(summary["vocabulary_games"], 2)
        self.assertEqual(summary["riddles_answered"], 2)
        self.assertEqual(summary["riddles_correct"], 1)
        self.assertEqual(summary["riddle_accuracy"], 50)
        self.assertEqual(summary["words_learned"], 1)
        self.assertEqual(summary["words_saved"], 1)
        self.assertEqual(summary["total_activities"], 6)
        self.assertEqual(report["history_total"], 6)
        self.assertEqual(len(report["history"]), 2)
        self.assertEqual(report["learned_words"][0]["id"], "es-efimero")
        self.assertEqual(next(item for item in report["best_results"] if item["mode"] == "memory")["moves"], 4)
        last = self.call("/progress/me?limit=2&offset=4", token=owner)["history"][-1]
        self.assertIsNone(last["completed_at"])
        self.assertEqual(last["mode"], "memory")
        different = self.call(f"/progress/me?user_id={owner_id}", token=other)
        self.assertEqual(different["summary"]["total_activities"], 1)
        self.assertEqual(different["saved_words"][0]["id"], "es-sosiego")
        self.assertEqual(different["learned_words"], [])

    def test_logout_legacy_token_and_challenge_ownership(self):
        owner, email, password = self.register()
        other, _, _ = self.register()
        legacy = create_access_token({"sub": email})
        identity = self.call("/auth/me", token=owner)
        self.assertEqual(self.call("/auth/me", token=legacy)["id"], identity["id"])
        self.call("/auth/passkeys", status=401)
        self.call("/auth/passkeys/options", {"name": "Device", "password": "incorrect"}, owner, status=401)
        options = self.call("/auth/passkeys/options", {"name": "Device", "password": password}, owner)
        credential = {"id": "AA", "rawId": "AA", "type": "public-key",
                      "response": {"clientDataJSON": "e30", "attestationObject": "AA"}}
        body = {"registration_id": options["registration_id"], "credential": credential}
        self.call("/auth/passkeys/verify", body, other, status=400)
        self.call("/auth/passkeys/verify", body, owner, status=400)
        self.call("/auth/passkeys/verify", body, owner, status=400)
        self.assertEqual(self.call("/auth/passkeys", token=owner), [])
        self.call("/auth/logout", {}, owner, status=204)
        self.call("/auth/logout", {}, owner, status=204)
        self.call("/progress/me", token=owner, status=401)
        self.call("/auth/me", token=owner, status=401)
        self.assertEqual(self.call("/auth/me", token=legacy)["id"], identity["id"])
        login = self.call("/auth/login", {"email": email, "password": password})["access_token"]
        self.assertEqual(self.call("/auth/me", token=login)["id"], identity["id"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
