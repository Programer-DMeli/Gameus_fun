from fastapi import APIRouter, Depends, Query

from app.adapters.inbound.http.dependencies import get_progress
from app.adapters.inbound.http.progress_schemas import ProgressResponse
from app.application.use_cases.progress import Progress
from app.auth import get_required_user
from app.models.user import User


router = APIRouter(prefix="/api/progress", tags=["progress"])


@router.get("/me", response_model=ProgressResponse)
def get_my_progress(
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    user: User = Depends(get_required_user),
    progress: Progress = Depends(get_progress),
):
    return ProgressResponse.from_report(progress.report(user.id, limit, offset))
