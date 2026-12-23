"""Consulta de resultados propios, sin crear registros derivados duplicados."""
from app.application.ports.progress import ProgressRepository
from app.application.ports.vocabulary import SavedWordsRepository
from app.domain.progress.report import ProgressReport, build_report, learned_ids


class Progress:
    def __init__(self, repository: ProgressRepository, saved_words: SavedWordsRepository):
        self.repository = repository
        self.saved_words = saved_words

    def report(self, user_id: int, limit: int = 20, offset: int = 0) -> ProgressReport:
        activities = self.repository.activities(user_id)
        learned = self.repository.words(learned_ids(activities))
        saved = self.saved_words.list(user_id)
        return build_report(activities, learned, saved, limit, offset)
