"""Adaptador HTTP para las operaciones de memoria."""
from fastapi import APIRouter, Depends

from app.adapters.inbound.http.dependencies import get_memory_games, get_vocabulary_games
from app.adapters.inbound.http.memory_schemas import FlipRequest, GameResponse, StartGameRequest
from app.application.use_cases.memory import MemoryGames
from app.application.use_cases.vocabulary import VocabularyGames
from app.auth import get_optional_user
from app.models.user import User

router = APIRouter(prefix="/api/game", tags=["game"])


@router.post("/start", response_model=GameResponse)
def start_game(
    request: StartGameRequest,
    games: MemoryGames = Depends(get_memory_games),
    vocabulary_games: VocabularyGames = Depends(get_vocabulary_games),
    user: User | None = Depends(get_optional_user),
):
    user_id = user.id if user else None
    if request.mode == "vocabulary":
        game = vocabulary_games.start(request.category, user_id)
    else:
        game = games.start_game(request.category, user_id)
    return GameResponse.from_game(game, games.clock())


@router.post("/flip", response_model=GameResponse)
def flip_card(
    request: FlipRequest,
    games: MemoryGames = Depends(get_memory_games),
    user: User | None = Depends(get_optional_user),
):
    game = games.flip_card(request.session_id, request.index, user.id if user else None)
    return GameResponse.from_game(game, games.clock())


@router.get("/status/{session_id}", response_model=GameResponse)
def game_status(
    session_id: str,
    games: MemoryGames = Depends(get_memory_games),
    user: User | None = Depends(get_optional_user),
):
    game = games.get_status(session_id, user.id if user else None)
    return GameResponse.from_game(game, games.clock())
