from datetime import datetime

from pydantic import BaseModel, ConfigDict

from app.adapters.inbound.http.vocabulary_schemas import WordResponse
from app.domain.progress.report import ProgressReport


class ActivityResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    mode: str
    category: str
    title: str
    completed_at: datetime | None
    time_seconds: int
    moves: int | None
    is_correct: bool | None
    word_ids: list[str]


class ProgressSummary(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    memory_games: int
    vocabulary_games: int
    riddles_answered: int
    riddles_correct: int
    riddle_accuracy: int | None
    words_learned: int
    words_saved: int
    total_time_seconds: int
    total_activities: int


class ProgressResponse(BaseModel):
    summary: ProgressSummary
    history: list[ActivityResponse]
    history_total: int
    best_results: list[ActivityResponse]
    learned_words: list[WordResponse]
    saved_words: list[WordResponse]

    @classmethod
    def from_report(cls, report: ProgressReport):
        return cls(
            summary=ProgressSummary.model_validate(report.summary),
            history=[ActivityResponse.model_validate(item) for item in report.history],
            history_total=report.history_total,
            best_results=[ActivityResponse.model_validate(item) for item in report.best_results],
            learned_words=[WordResponse.from_word(word) for word in report.learned_words],
            saved_words=[WordResponse.from_word(word) for word in report.saved_words],
        )
