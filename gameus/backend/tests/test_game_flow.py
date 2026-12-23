"""Prueba real de memoria, autenticación, Redis y PostgreSQL (crea datos de prueba).

Desde gameus: Get-Content -Raw backend/tests/test_game_flow.py | docker compose exec -T backend python -
"""
import json
import time
import unittest
import urllib.request
import urllib.error
import uuid
from concurrent.futures import ThreadPoolExecutor

from app.db import SessionLocal
from app.models.score import Score
from app.models.user import User

BASE_URL = "http://127.0.0.1:8000/api"


def request(path, data=None, token=None):
    body = json.dumps(data).encode() if data is not None else None
    headers = {"Content-Type": "application/json"}
    if token:
        headers["Authorization"] = "Bearer " + token
    req = urllib.request.Request(BASE_URL + path, data=body, headers=headers)
    with urllib.request.urlopen(req, timeout=15) as response:
        return json.load(response)


class GameFlowTest(unittest.TestCase):
    def expect_status(self, status, path, data=None, token=None):
        with self.assertRaises(urllib.error.HTTPError) as error:
            request(path, data, token)
        self.assertEqual(error.exception.code, status)

    def play(self, category, token=None):
        game = request("/game/start", {"category": category}, token)
        session = game["session_id"]
        self.assertEqual(len(game["cards"]), 12)
        self.assertTrue(all(card["label"] is None and not card["flipped"] for card in game["cards"]))
        self.expect_status(409, "/scores", {"session_id": session}, token)
        self.expect_status(400, "/game/flip", {"session_id": session, "index": -1}, token)

        def flip(index):
            return request("/game/flip", {"session_id": session, "index": index}, token)

        # Descubrir las cartas a través de la API pública, recordando cada símbolo.
        known = {}
        moves = 0
        mismatches = 0
        for first in range(0, len(game["cards"]), 2):
            state = flip(first)
            self.assertEqual(flip(first)["moves"], moves)
            known[first] = state["cards"][first]["label"]
            state = flip(first + 1)
            known[first + 1] = state["cards"][first + 1]["label"]
            moves += 1
            self.assertEqual(state["moves"], moves)
            if state["hide_after_ms"]:
                mismatches += 1
                blocked = flip((first + 2) % len(game["cards"]))
                self.assertEqual(blocked["moves"], moves)
                self.assertEqual(blocked["cards"], state["cards"])
                time.sleep(state["hide_after_ms"] / 1000 + 0.1)
                state = request(f"/game/status/{session}", token=token)
                self.assertTrue(all(card["label"] is None for card in state["cards"] if not card["matched"]))

        self.assertEqual(len(set(known.values())), 6)
        for first, label in known.items():
            if state["cards"][first]["matched"]:
                continue
            second = next(i for i, value in known.items() if i != first and value == label)
            flip(first)
            state = flip(second)
            self.assertTrue(state["cards"][first]["matched"])
            moves += 1
        self.assertTrue(state["completed"])
        self.assertEqual(state["moves"], moves)
        self.assertEqual(moves, 6 + mismatches)
        self.assertEqual(flip(0)["moves"], moves)
        return state

    def test_categories_and_full_games(self):
        categories = request("/categories")
        self.assertEqual(set(categories), {"animales", "paises", "ingles", "figuras", "frutas"})
        for category in categories:
            with self.subTest(category=category):
                self.assertEqual(len(set(request(f"/categories/{category}"))), 6)
                game = self.play(category)
                payload = {"session_id": game["session_id"], "user": "prueba-integracion", "moves": 0}
                with ThreadPoolExecutor(max_workers=4) as executor:
                    scores = list(executor.map(lambda _: request("/scores", payload), range(4)))
                saved = scores[0]
                self.assertTrue(all(score == saved for score in scores))
                self.assertEqual(saved["moves"], game["moves"])
                self.assertEqual(saved["time_seconds"], game["time_elapsed"])
                self.assertEqual(request("/scores", {"session_id": game["session_id"]})["id"], saved["id"])
                with SessionLocal() as db:
                    persisted = db.query(Score).filter_by(session_id=game["session_id"]).one()
                    self.assertEqual(persisted.id, saved["id"])
                    self.assertIsNone(persisted.user_id)
                leaderboard = request(f"/scores/{category}")
                self.assertEqual(leaderboard, sorted(leaderboard, key=lambda s: (s["moves"], s["time_seconds"], s["id"])))

    def test_authentication_and_owned_results(self):
        suffix = uuid.uuid4().hex
        user = {"email": f"{suffix}@example.invalid", "username": f"test-{suffix}", "password": suffix}
        token = request("/auth/register", user)["access_token"]
        self.expect_status(400, "/auth/register", user)
        self.expect_status(401, "/auth/login", {"email": user["email"], "password": "incorrecta"})
        login = request("/auth/login", {"email": user["email"], "password": user["password"]})
        self.assertEqual(request("/auth/me", token=login["access_token"])["email"], user["email"])
        with SessionLocal() as db:
            account = db.query(User).filter_by(email=user["email"]).one()
            self.assertNotEqual(account.hashed_password, user["password"])
            user_id = account.id

        game = self.play("ingles", token)
        session = game["session_id"]
        self.expect_status(403, f"/game/status/{session}")
        self.expect_status(403, "/game/flip", {"session_id": session, "index": 0})
        self.expect_status(403, "/scores", {"session_id": session})
        saved = request("/scores", {"session_id": session, "user": "suplantación"}, token)
        self.assertEqual(saved["user"], user["username"])
        self.expect_status(403, "/scores", {"session_id": session})
        with SessionLocal() as db:
            self.assertEqual(db.query(Score).filter_by(session_id=session).one().user_id, user_id)

    def test_concurrent_flips_and_errors(self):
        game = request("/game/start", {"category": "animales"})
        session = game["session_id"]
        with ThreadPoolExecutor(max_workers=4) as executor:
            list(executor.map(lambda _: request("/game/flip", {"session_id": session, "index": 0}), range(4)))
        game = request(f"/game/status/{session}")
        self.assertEqual(game["moves"], 0)
        self.assertEqual(sum(card["flipped"] for card in game["cards"]), 1)
        with ThreadPoolExecutor(max_workers=2) as executor:
            list(executor.map(lambda index: request("/game/flip", {"session_id": session, "index": index}), [1, 2]))
        game = request(f"/game/status/{session}")
        self.assertEqual(game["moves"], 1)
        self.assertLessEqual(sum(card["flipped"] and not card["matched"] for card in game["cards"]), 2)
        self.expect_status(400, "/game/start", {"category": "no-existe"})
        self.expect_status(404, "/game/flip", {"session_id": "no-existe", "index": 0})
        self.expect_status(404, "/scores", {"session_id": "no-existe"})
        self.expect_status(401, "/game/start", {"category": "animales"}, "invalido")


if __name__ == "__main__":
    unittest.main(verbosity=2)
