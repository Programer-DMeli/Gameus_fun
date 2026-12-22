from fastapi import APIRouter

router = APIRouter(prefix="/scores", tags=["scores"])

@router.post("")
def submit_score():
    return {"message": "Puntuación recibida"}

@router.get("/{category}")
def get_leaderboard(category: str):
    return {"category": category, "leaderboard": []}