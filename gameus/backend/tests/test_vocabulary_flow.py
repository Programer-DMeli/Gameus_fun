"""Verificación del diccionario contra la API, Redis y PostgreSQL reales."""
import json
import time
import unittest
import urllib.error
import urllib.request
import uuid
from concurrent.futures import ThreadPoolExecutor

from app.adapters.inbound.http.dependencies import redis_client
from app.db import SessionLocal
from app.models.score import Score
from app.models.user import User
from app.models.vocabulary import SavedWord, VocabularyWord


BASE_URL = "http://127.0.0.1:8000/api"


def request(path, data=None, token=None, method=None):
    headers = {"Content-Type": "application/json"}
    if token:
        headers["Authorization"] = "Bearer " + token
    body = json.dumps(data).encode() if data is not None else None
    req = urllib.request.Request(BASE_URL + path, data=body, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=15) as response:
            return response.status, json.load(response) if response.status != 204 else None
    except urllib.error.HTTPError as error:
        return error.code, json.load(error)


class VocabularyFlowTest(unittest.TestCase):
    def call(self, path, data=None, token=None, status=200, method=None):
        code, result = request(path, data, token, method)
        self.assertEqual(code, status, result)
        return result

    def register(self):
        identity = uuid.uuid4().hex
        email = f"{identity}@example.invalid"
        token = self.call("/auth/register", {
            "email": email, "username": f"vocab-{identity}", "password": identity,
        })["access_token"]
        return token, email

    def start(self, category, token=None, status=200):
        return self.call("/game/start", {"category": category, "mode": "vocabulary"}, token, status)

    def flip(self, session_id, index, token=None, status=200):
        return self.call("/game/flip", {"session_id": session_id, "index": index}, token, status)

    def test_catalog_and_semantic_game(self):
        collections = self.call("/vocabulary/collections")
        self.assertEqual(len(collections), 3)
        word_ids = set()
        for collection in collections:
            detail = self.call(f"/vocabulary/collections/{collection['id']}")
            self.assertEqual(len(detail["words"]), 6)
            for word in detail["words"]:
                self.assertEqual(self.call(f"/vocabulary/words/{word['id']}"), word)
                self.assertTrue(word["definition"] and word["example"])
                word_ids.add(word["id"])
        self.assertEqual(len(word_ids), 18)
        self.call("/vocabulary/collections/ausente", status=404)
        self.call("/vocabulary/words/ausente", status=404)
        self.start("ausente", status=404)

        token, email = self.register()
        game = self.start("es-matices", token)
        session_id = game["session_id"]
        self.assertEqual(game["mode"], "vocabulary")
        self.assertEqual(len(game["cards"]), 12)
        self.assertTrue(all(card["label"] is None and card["kind"] is None for card in game["cards"]))
        self.assertEqual(game["matched_word_ids"], [])
        self.call("/scores", {"session_id": session_id}, token, status=409)

        # Inspección privada de la baraja, solo para elegir las parejas de forma determinista.
        deck = json.loads(redis_client.get(f"gameus:session:{session_id}"))["cards"]
        self.assertEqual(len({card["pair_id"] for card in deck}), 6)
        first = deck[0]
        wrong = next(card for card in deck if card["pair_id"] != first["pair_id"])
        exposed = self.flip(session_id, first["id"], token)
        self.assertEqual(exposed["matched_word_ids"], [])
        self.assertEqual(exposed["cards"][first["id"]]["label"], first["label"])
        mismatch = self.flip(session_id, wrong["id"], token)
        self.assertGreater(mismatch["hide_after_ms"], 0)
        self.assertEqual(mismatch["matched_word_ids"], [])
        time.sleep(mismatch["hide_after_ms"] / 1000 + .12)
        resumed = self.call(f"/game/status/{session_id}", token=token)
        self.assertTrue(all(card["label"] is None for card in resumed["cards"]))

        pairs = {}
        for card in deck:
            pairs.setdefault(card["pair_id"], []).append(card)
        for word_id, (left, right) in pairs.items():
            self.assertNotEqual(left["label"], right["label"])
            self.flip(session_id, left["id"], token)
            game = self.flip(session_id, right["id"], token)
            self.assertIn(word_id, game["matched_word_ids"])
            self.assertTrue(game["cards"][right["id"]]["matched"])
        self.assertTrue(game["completed"])
        self.assertEqual(set(game["matched_word_ids"]), set(pairs))
        self.assertEqual(game["moves"], 7)
        record = self.call("/scores", {"session_id": session_id}, token)
        self.assertEqual(record["mode"], "vocabulary")
        self.assertEqual(set(record["word_ids"]), set(pairs))
        self.assertEqual(self.call("/scores", {"session_id": session_id}, token), record)
        self.assertEqual(self.call("/scores/es-matices"), [])
        with SessionLocal() as db:
            owner = db.query(User).filter_by(email=email).one()
            stored = db.query(Score).filter_by(session_id=session_id).one()
            self.assertEqual(stored.user_id, owner.id)
            self.assertEqual(set(stored.word_ids), set(pairs))
            self.assertEqual(db.query(VocabularyWord).count(), 18)

    def test_saved_words_and_review_isolation(self):
        owner, email = self.register()
        other, _ = self.register()
        self.call("/vocabulary/saved", status=401)
        self.call("/vocabulary/saved", {"word_id": "es-efimero"}, status=401)
        self.start("saved", status=401)
        self.start("saved", owner, status=409)
        self.call("/vocabulary/saved", {"word_id": "ausente"}, owner, status=404)
        self.call("/vocabulary/saved", {"word_id": "es-efimero", "user_id": 999}, owner, status=422)
        with ThreadPoolExecutor(max_workers=4) as executor:
            responses = list(executor.map(lambda _: request("/vocabulary/saved", {"word_id": "es-efimero"}, owner), range(4)))
        self.assertTrue(all(code == 200 for code, _ in responses))
        words = self.call("/vocabulary/saved", token=owner)
        self.assertEqual([word["id"] for word in words], ["es-efimero"])
        self.assertEqual(self.call("/vocabulary/saved", token=other), [])
        with SessionLocal() as db:
            user = db.query(User).filter_by(email=email).one()
            self.assertEqual(db.query(SavedWord).filter_by(user_id=user.id, word_id="es-efimero").count(), 1)

        game = self.start("saved", owner)
        session_id = game["session_id"]
        self.assertEqual(len(game["cards"]), 2)
        self.call(f"/game/status/{session_id}", token=other, status=403)
        self.flip(session_id, 0, other, status=403)
        self.flip(session_id, 0, owner)
        completed = self.flip(session_id, 1, owner)
        self.assertTrue(completed["completed"])
        self.assertEqual(completed["matched_word_ids"], ["es-efimero"])
        self.assertEqual(self.call("/scores", {"session_id": session_id}, owner)["word_ids"], ["es-efimero"])
        self.call("/vocabulary/saved/es-efimero", token=other, status=204, method="DELETE")
        self.assertEqual(len(self.call("/vocabulary/saved", token=owner)), 1)
        self.call("/vocabulary/saved/es-efimero", token=owner, status=204, method="DELETE")
        self.call("/vocabulary/saved/es-efimero", token=owner, status=204, method="DELETE")
        self.assertEqual(self.call("/vocabulary/saved", token=owner), [])


if __name__ == "__main__":
    unittest.main(verbosity=2)
