"""Actividad personal y cálculo de indicadores a partir de resultados persistidos."""
from dataclasses import dataclass
from datetime import datetime, timezone

from app.domain.vocabulary.word import Word


@dataclass(frozen=True)
class Activity:
    id: str
    mode: str
    category: str
    title: str
    completed_at: datetime | None
    time_seconds: int
    moves: int | None = None
    is_correct: bool | None = None
    word_ids: tuple[str, ...] = ()


@dataclass(frozen=True)
class Summary:
    memory_games: int
    vocabulary_games: int
    riddles_answered: int
    riddles_correct: int
    riddle_accuracy: int | None
    words_learned: int
    words_saved: int
    total_time_seconds: int
    total_activities: int


@dataclass(frozen=True)
class ProgressReport:
    summary: Summary
    history: list[Activity]
    history_total: int
    best_results: list[Activity]
    learned_words: list[Word]
    saved_words: list[Word]


def learned_ids(activities: list[Activity]) -> set[str]:
    return {word_id for activity in activities if activity.mode == "vocabulary" for word_id in activity.word_ids}


def build_report(activities: list[Activity], learned: list[Word], saved: list[Word], limit: int, offset: int) -> ProgressReport:
    riddles = [activity for activity in activities if activity.mode == "riddle"]
    correct = sum(activity.is_correct is True for activity in riddles)
    summary = Summary(
        memory_games=sum(activity.mode == "memory" for activity in activities),
        vocabulary_games=sum(activity.mode == "vocabulary" for activity in activities),
        riddles_answered=len(riddles),
        riddles_correct=correct,
        riddle_accuracy=round(100 * correct / len(riddles)) if riddles else None,
        words_learned=len(learned_ids(activities)),
        words_saved=len(saved),
        total_time_seconds=sum(activity.time_seconds for activity in activities),
        total_activities=len(activities),
    )

    best = {}
    for activity in activities:
        if activity.moves is None:
            continue
        key = (activity.mode, activity.category)
        existing = best.get(key)
        if existing is None or (activity.moves, activity.time_seconds, activity.id) < (existing.moves, existing.time_seconds, existing.id):
            best[key] = activity

    earliest = datetime.min.replace(tzinfo=timezone.utc)
    history = sorted(activities, key=lambda activity: (activity.completed_at or earliest, activity.id), reverse=True)
    return ProgressReport(
        summary=summary,
        history=history[offset:offset + limit],
        history_total=len(history),
        best_results=sorted(best.values(), key=lambda activity: (activity.mode, activity.title)),
        learned_words=learned,
        saved_words=saved,
    )
