"""Pruebas de aplicación y dominio sin infraestructura."""
import unittest
from copy import deepcopy
from dataclasses import replace

from app.application.use_cases.memory import MemoryGames
from app.application.use_cases.scores import MemoryScores
from app.domain.memory.errors import (
    GameNotCompleted, InvalidCardIndex, InvalidCategory, SessionForbidden, SessionNotFound,
)


class InMemorySessions:
    def __init__(self):
        self.games = {}

    def create(self, game):
        self.games[game.session_id] = deepcopy(game)

    def update(self, session_id, operation):
        if session_id not in self.games:
            raise SessionNotFound()
        game = deepcopy(self.games[session_id])
        operation(game)
        self.games[session_id] = deepcopy(game)
        return game


class InMemoryResults:
    def __init__(self):
        self.results = {}

    def find(self, session_id):
        return self.results.get(session_id)

    def save_once(self, result):
        if result.session_id not in self.results:
            self.results[result.session_id] = replace(result, id=len(self.results) + 1)
        return self.results[result.session_id]

    def leaderboard(self, category):
        return sorted((r for r in self.results.values() if r.category == category),
                      key=lambda r: (r.moves, r.time_seconds, r.id))[:20]


class MemoryTest(unittest.TestCase):
    def setUp(self):
        self.now = 100
        self.sessions = InMemorySessions()
        self.games = MemoryGames(self.sessions, lambda: self.now)
        self.results = InMemoryResults()
        self.scores = MemoryScores(self.games, self.results)

    def test_complete_and_record(self):
        game = self.games.start_game(" FRUTAS ")
        self.assertEqual(len(game.cards), 12)
        self.assertTrue(all(card.visible_label is None for card in game.cards))
        with self.assertRaises(GameNotCompleted):
            self.scores.record(game.session_id, "invitado")

        pairs = {}
        for card in game.cards:
            pairs.setdefault(card.label, []).append(card.id)
        self.assertEqual(len(pairs), 6)
        for first, second in pairs.values():
            self.games.flip_card(game.session_id, first)
            game = self.games.flip_card(game.session_id, second)
            self.now += 2
        self.assertTrue(game.completed)
        self.assertEqual(game.moves, 6)
        self.assertEqual(game.elapsed_seconds(self.now), 10)
        self.assertEqual(self.games.flip_card(game.session_id, 0).moves, 6)
        result = self.scores.record(game.session_id, "invitado")
        self.assertEqual(result.moves, 6)
        self.assertEqual(result.time_seconds, 10)
        self.sessions.games.clear()  # El resultado sobrevive a la expiración.
        self.assertEqual(self.scores.record(game.session_id, "otro alias"), result)
        self.assertEqual(self.scores.leaderboard("FRUTAS"), [result])

    def test_mismatch_and_resume(self):
        game = self.games.start_game("animales")
        first = game.cards[0]
        second = next(card for card in game.cards if card.label != first.label)
        third = next(card for card in game.cards if card.id not in (first.id, second.id))
        self.games.flip_card(game.session_id, first.id)
        self.assertEqual(self.games.flip_card(game.session_id, first.id).moves, 0)
        mismatch = self.games.flip_card(game.session_id, second.id)
        self.assertEqual(mismatch.moves, 1)
        self.assertEqual(mismatch.hide_after_ms(self.now), 1000)
        self.assertEqual(self.games.flip_card(game.session_id, third.id), mismatch)
        self.now += 1
        resumed = self.games.get_status(game.session_id)
        self.assertTrue(all(card.visible_label is None for card in resumed.cards))
        self.assertEqual(resumed.moves, 1)

    def test_invalid_and_protected_sessions(self):
        with self.assertRaises(InvalidCategory):
            self.games.start_game("ausente")
        with self.assertRaises(SessionNotFound):
            self.games.get_status("ausente")
        game = self.games.start_game("ingles", user_id=10)
        with self.assertRaises(SessionForbidden):
            self.games.get_status(game.session_id, 11)
        with self.assertRaises(SessionForbidden):
            self.games.flip_card(game.session_id, 0)
        with self.assertRaises(SessionForbidden):
            self.scores.record(game.session_id, "otro")
        with self.assertRaises(InvalidCardIndex):
            self.games.flip_card(game.session_id, -1, 10)
        with self.assertRaises(InvalidCardIndex):
            self.games.flip_card(game.session_id, 12, 10)
        self.assertEqual(self.games.get_status(game.session_id, 10), game)


if __name__ == "__main__":
    unittest.main(verbosity=2)
