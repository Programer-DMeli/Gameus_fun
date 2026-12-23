"""Contenido y reglas de un acertijo de selección múltiple."""
from dataclasses import dataclass
from enum import Enum

from app.domain.riddles.errors import InvalidOption


class Topic(str, Enum):
    LOGIC = "logica"
    PATTERNS = "patrones"
    SEQUENCES = "secuencias"
    DEDUCTION = "deduccion"


class Difficulty(str, Enum):
    BASIC = "basico"
    INTERMEDIATE = "intermedio"


@dataclass(frozen=True)
class Choice:
    id: str
    text: str


@dataclass(frozen=True)
class Riddle:
    id: str
    title: str
    topic: Topic
    difficulty: Difficulty
    question: str
    choices: tuple[Choice, ...]
    correct_option_id: str
    explanation: str

    def evaluate(self, option_id: str) -> bool:
        if not any(choice.id == option_id for choice in self.choices):
            raise InvalidOption()
        return option_id == self.correct_option_id
