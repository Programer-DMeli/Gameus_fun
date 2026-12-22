"""Endpoints de puntuaciones para la API de Gameus."""

from fastapi import APIRouter

router = APIRouter(prefix="/api/scores", tags=["scores"])

# Placeholder - en un proyecto real, esto conectaría con la base de datos
@router.post("")
async def post_score():
    """Enviar la puntuación final después de una partida."""
    return {"id": 1, "score": "pending"}

@router.get("/{category}")
async def get_scores(category: str):
    """Obtener tabla de clasificación para una categoría."""
    return []