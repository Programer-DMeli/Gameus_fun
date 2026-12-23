import unittest
from datetime import datetime, timedelta, timezone

from app.application.use_cases.progress import Progress
from app.domain.progress.report import Activity
from app.domain.vocabulary.catalog import WORDS


class Repository:
    def __init__(self, activities):
        self.records = activities

    def activities(self, user_id):
        return self.records.get(user_id, [])

    def words(self, ids):
        return [word for word in WORDS if word.id in ids]


class Saved:
    def list(self, user_id):
        return [WORDS[0]] if user_id == 1 else []


class ProgressTest(unittest.TestCase):
    def test_aggregation_and_pagination(self):
        today = datetime(2026, 1, 1, tzinfo=timezone.utc)
        word = WORDS[0].id
        records = [
            Activity("game:1", "memory", "animales", "Animales", None, 12, moves=5),
            Activity("game:2", "memory", "animales", "Animales", today, 10, moves=5),
            Activity("game:3", "vocabulary", "saved", "Repaso", today, 3, moves=1, word_ids=(word,)),
            Activity("game:4", "vocabulary", "saved", "Repaso", today, 2, moves=1, word_ids=(word,)),
            Activity("riddle:1", "riddle", "logica", "Reto uno", today + timedelta(seconds=1), 6, is_correct=True),
            Activity("riddle:2", "riddle", "logica", "Reto dos", today + timedelta(seconds=2), 7, is_correct=False),
        ]
        service = Progress(Repository({1: records}), Saved())
        report = service.report(1, limit=2)
        self.assertEqual(report.history_total, 6)
        self.assertEqual([activity.id for activity in report.history], ["riddle:2", "riddle:1"])
        self.assertEqual(report.summary.memory_games, 2)
        self.assertEqual(report.summary.vocabulary_games, 2)
        self.assertEqual(report.summary.riddles_correct, 1)
        self.assertEqual(report.summary.riddle_accuracy, 50)
        self.assertEqual(report.summary.words_learned, 1)
        self.assertEqual(report.summary.words_saved, 1)
        self.assertEqual(report.summary.total_time_seconds, 40)
        self.assertEqual({activity.id for activity in report.best_results}, {"game:2", "game:4"})
        self.assertEqual(service.report(1, limit=2, offset=4).history[-1].completed_at, None)

    def test_empty_account(self):
        report = Progress(Repository({}), Saved()).report(99)
        self.assertEqual(report.summary.total_activities, 0)
        self.assertIsNone(report.summary.riddle_accuracy)
        self.assertEqual(report.history, [])
        self.assertEqual(report.best_results, [])
        self.assertEqual(report.saved_words, [])
        self.assertEqual(report.learned_words, [])


if __name__ == "__main__":
    unittest.main(verbosity=2)
