"""Adaptador HTTP para el registro de resultados y la clasificación."""
from fastapi import APIRouter, Depends

from app.adapters.inbound.http.dependencies import get_memory_scores
from app.adapters.inbound.http.memory_schemas import ScoreRequest, ScoreResponse
from app.application.use_cases.scores import MemoryScores
from app.auth import get_optional_user
from app.models.user import User

router = APIRouter(prefix="/api/scores", tags=["scores"])


@router.post("", response_model=ScoreResponse)
def post_score(
    request: ScoreRequest,
    scores: MemoryScores = Depends(get_memory_scores),
    user: User | None = Depends(get_optional_user),
):
    result = scores.record(request.session_id, user.username[:80] if user else request.user,
                           user.id if user else None)
    return ScoreResponse.from_result(result)


@router.get("/{category}", response_model=list[ScoreResponse])
def get_scores(category: str, scores: MemoryScores = Depends(get_memory_scores)):
    return [ScoreResponse.from_result(result) for result in scores.leaderboard(category)]
