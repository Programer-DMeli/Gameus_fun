"""Contratos públicos de acertijos. La solución solo se serializa al completar."""
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from app.application.use_cases.riddles import RiddleSession
from app.domain.riddles.riddle import Difficulty, Riddle, Topic


class StartRiddleRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    riddle_id: str = Field(min_length=1, max_length=80)


class AnswerRiddleRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    attempt_id: UUID
    option_id: str = Field(min_length=1, max_length=20)


class RiddleSummary(BaseModel):
    id: str
    title: str
    topic: Topic
    difficulty: Difficulty

    @classmethod
    def from_riddle(cls, riddle: Riddle):
        return cls(id=riddle.id, title=riddle.title, topic=riddle.topic, difficulty=riddle.difficulty)


class ChoiceResponse(BaseModel):
    id: str
    text: str


class RiddleQuestion(RiddleSummary):
    question: str
    choices: list[ChoiceResponse]

    @classmethod
    def from_riddle(cls, riddle: Riddle):
        return cls(
            **RiddleSummary.from_riddle(riddle).model_dump(),
            question=riddle.question,
            choices=[ChoiceResponse(id=choice.id, text=choice.text) for choice in riddle.choices],
        )


class AnswerResult(BaseModel):
    selected_option_id: str
    correct_option_id: str
    is_correct: bool
    explanation: str
    time_seconds: int


class AttemptResponse(BaseModel):
    attempt_id: str
    riddle: RiddleQuestion
    completed: bool
    result: AnswerResult | None

    @classmethod
    def from_session(cls, session: RiddleSession):
        riddle, attempt = session.riddle, session.attempt
        result = None
        if attempt.completed:
            result = AnswerResult(
                selected_option_id=attempt.selected_option_id,
                correct_option_id=riddle.correct_option_id,
                is_correct=attempt.is_correct,
                explanation=riddle.explanation,
                time_seconds=attempt.elapsed_seconds,
            )
        return cls(attempt_id=attempt.id, riddle=RiddleQuestion.from_riddle(riddle),
                   completed=attempt.completed, result=result)
