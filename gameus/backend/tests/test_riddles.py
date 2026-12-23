"""Pruebas independientes de infraestructura del catálogo y los intentos."""
import unittest
from copy import deepcopy
from datetime import datetime, timedelta, timezone

from app.application.use_cases.riddles import RiddleGames
from app.domain.riddles.catalog import INITIAL_RIDDLES
from app.domain.riddles.errors import (
    AttemptAlreadyCompleted, AttemptForbidden, AttemptNotFound, InvalidOption, RiddleNotFound,
)
from app.domain.riddles.riddle import Difficulty, Topic


class InMemoryCatalog:
    def __init__(self):
        self.riddles = {riddle.id: riddle for riddle in INITIAL_RIDDLES}

    def list(self, topic=None, difficulty=None):
        return [
            riddle for riddle in self.riddles.values()
            if (topic is None or riddle.topic == topic)
            and (difficulty is None or riddle.difficulty == difficulty)
        ]

    def find(self, riddle_id):
        return self.riddles.get(riddle_id)


class InMemoryAttempts:
    def __init__(self):
        self.attempts = {}

    def create(self, attempt):
        self.attempts[attempt.id] = deepcopy(attempt)

    def find(self, attempt_id):
        return deepcopy(self.attempts.get(attempt_id))

    def update(self, attempt_id, operation):
        attempt = self.find(attempt_id)
        if attempt is None:
            raise AttemptNotFound()
        operation(attempt)
        self.attempts[attempt_id] = deepcopy(attempt)
        return attempt


class RiddleTest(unittest.TestCase):
    def setUp(self):
        self.now = datetime(2026, 1, 1, tzinfo=timezone.utc)
        self.attempts = InMemoryAttempts()
        self.games = RiddleGames(InMemoryCatalog(), self.attempts, lambda: self.now)

    def test_catalog_is_complete_and_filterable(self):
        riddles = self.games.list_riddles()
        self.assertEqual(len(riddles), 12)
        self.assertEqual(len({riddle.id for riddle in riddles}), 12)
        self.assertEqual({riddle.topic for riddle in riddles}, set(Topic))
        self.assertEqual({riddle.difficulty for riddle in riddles}, set(Difficulty))
        for riddle in riddles:
            self.assertEqual(len({choice.id for choice in riddle.choices}), 4)
            self.assertEqual(sum(riddle.evaluate(choice.id) for choice in riddle.choices), 1)
            self.assertTrue(riddle.explanation)
        filtered = self.games.list_riddles(Topic.DEDUCTION, Difficulty.INTERMEDIATE)
        self.assertEqual(len(filtered), 2)
        self.assertTrue(all(riddle.topic == Topic.DEDUCTION for riddle in filtered))

    def test_correct_answer_and_idempotent_retry(self):
        session = self.games.start("biblioteca-silenciosa")
        self.assertFalse(session.attempt.completed)
        self.now += timedelta(seconds=14)
        completed = self.games.answer(session.attempt.id, "b")
        self.assertTrue(completed.attempt.completed)
        self.assertTrue(completed.attempt.is_correct)
        self.assertEqual(completed.attempt.elapsed_seconds, 14)
        self.now += timedelta(seconds=10)
        self.assertEqual(self.games.answer(session.attempt.id, "b"), completed)
        self.assertEqual(self.games.status(session.attempt.id), completed)
        with self.assertRaises(AttemptAlreadyCompleted):
            self.games.answer(session.attempt.id, "a")
        self.assertEqual(len(self.attempts.attempts), 1)

    def test_incorrect_answer_is_valid_and_invalid_option_leaves_attempt_open(self):
        session = self.games.start("escalera-numerica")
        with self.assertRaises(InvalidOption):
            self.games.answer(session.attempt.id, "unknown")
        self.assertFalse(self.games.status(session.attempt.id).attempt.completed)
        completed = self.games.answer(session.attempt.id, "a")
        self.assertTrue(completed.attempt.completed)
        self.assertFalse(completed.attempt.is_correct)
        self.assertEqual(completed.riddle.correct_option_id, "d")
        self.assertEqual(self.games.answer(session.attempt.id, "a"), completed)

    def test_missing_content_and_attempt_ownership(self):
        with self.assertRaises(RiddleNotFound):
            self.games.start("ausente")
        with self.assertRaises(AttemptNotFound):
            self.games.status("ausente")
        with self.assertRaises(AttemptNotFound):
            self.games.answer("ausente", "a")
        session = self.games.start("biblioteca-silenciosa", user_id=10)
        for user_id in (None, 11):
            with self.assertRaises(AttemptForbidden):
                self.games.status(session.attempt.id, user_id)
            with self.assertRaises(AttemptForbidden):
                self.games.answer(session.attempt.id, "b", user_id)
        self.assertFalse(self.games.status(session.attempt.id, 10).attempt.completed)
        self.assertEqual(self.games.answer(session.attempt.id, "b", 10).attempt.user_id, 10)


if __name__ == "__main__":
    unittest.main(verbosity=2)
