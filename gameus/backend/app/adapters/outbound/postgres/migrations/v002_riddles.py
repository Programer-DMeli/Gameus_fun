"""Incorpora el catálogo inicial de acertijos, conservando los contenidos existentes."""
from dataclasses import asdict

from sqlalchemy.dialects.postgresql import insert

from app.domain.riddles.catalog import INITIAL_RIDDLES
from app.models.riddle import RiddleContent


def upgrade(connection):
    records = [
        {
            "id": riddle.id,
            "title": riddle.title,
            "topic": riddle.topic.value,
            "difficulty": riddle.difficulty.value,
            "question": riddle.question,
            "choices": [asdict(choice) for choice in riddle.choices],
            "correct_option_id": riddle.correct_option_id,
            "explanation": riddle.explanation,
        }
        for riddle in INITIAL_RIDDLES
    ]
    connection.execute(insert(RiddleContent).values(records).on_conflict_do_nothing(
        index_elements=[RiddleContent.id],
    ))
