"""Adaptador HTTP del catálogo y los intentos de acertijos."""
from uuid import UUID

from fastapi import APIRouter, Depends

from app.adapters.inbound.http.dependencies import get_riddle_games
from app.adapters.inbound.http.riddle_schemas import (
    AnswerRiddleRequest, AttemptResponse, RiddleSummary, StartRiddleRequest,
)
from app.application.use_cases.riddles import RiddleGames
from app.auth import get_optional_user
from app.domain.riddles.riddle import Difficulty, Topic
from app.models.user import User

router = APIRouter(prefix="/api/riddles", tags=["riddles"])


@router.get("", response_model=list[RiddleSummary])
def list_riddles(
    topic: Topic | None = None,
    difficulty: Difficulty | None = None,
    games: RiddleGames = Depends(get_riddle_games),
):
    return [RiddleSummary.from_riddle(riddle) for riddle in games.list_riddles(topic, difficulty)]


@router.post("/start", response_model=AttemptResponse)
def start_riddle(
    request: StartRiddleRequest,
    games: RiddleGames = Depends(get_riddle_games),
    user: User | None = Depends(get_optional_user),
):
    return AttemptResponse.from_session(games.start(request.riddle_id, user.id if user else None))


@router.get("/status/{attempt_id}", response_model=AttemptResponse)
def riddle_status(
    attempt_id: UUID,
    games: RiddleGames = Depends(get_riddle_games),
    user: User | None = Depends(get_optional_user),
):
    return AttemptResponse.from_session(games.status(str(attempt_id), user.id if user else None))


@router.post("/answer", response_model=AttemptResponse)
def answer_riddle(
    request: AnswerRiddleRequest,
    games: RiddleGames = Depends(get_riddle_games),
    user: User | None = Depends(get_optional_user),
):
    return AttemptResponse.from_session(
        games.answer(str(request.attempt_id), request.option_id, user.id if user else None)
    )
