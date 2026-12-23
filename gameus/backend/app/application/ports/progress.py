from typing import Protocol

from app.domain.progress.report import Activity
from app.domain.vocabulary.word import Word


class ProgressRepository(Protocol):
    def activities(self, user_id: int) -> list[Activity]: ...

    def words(self, ids: set[str]) -> list[Word]: ...
