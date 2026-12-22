from fastapi import APIRouter

router = APIRouter(prefix="/game", tags=["game"])

@router.post("/start")
def start_game():
    return {"message": "Iniciar juego"}

@router.post("/flip")
def flip_card():
    return {"message": "Voltear carta"}

@router.get("/status/{session_id}")
def get_status(session_id: str):
    return {"session_id": session_id, "exposed": [], "moves": 0, "time_elapsed": 0}