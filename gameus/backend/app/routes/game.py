"""Endpoints de lógica del juego para la API de Gameus."""

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
import uuid
import json
import redis
import os

router = APIRouter(prefix="/api/game", tags=["game"])

# Conexión a Redis
redis_client = redis.Redis.from_url(os.getenv("REDIS_URL", "redis://redis:6379/0"))


class StartGameRequest(BaseModel):
    category: str


class FlipRequest(BaseModel):
    session_id: str
    index: int


@router.post("/start")
async def start_game(request: StartGameRequest):
    """Iniciar una nueva sesión de juego."""
    # Generar session_id
    session_id = str(uuid.uuid4())
    
    # Lista de cartas por categoría (placeholder)
    cards_data = {
        "animales": ["🐱", "🐶", "🐱", "🐶", "🐺", "🐶", "🐺", "🐱"],
        "paises": ["🇪🇸", "🇺🇸", "🇪🇸", "🇺🇸", "🇲🇽", "🇺🇸", "🇲🇽", "🇯🇵"],
        "ingles": ["cat", "dog", "cat", "dog", "house", "car", "house", "car"],
        "figuras": ["🟢", "🔵", "🟢", "🔵", "🟡", "🔴", "🟡", "🔴"],
        "frutas": ["🍎", "🍌", "🍎", "🍌", "🍇", "🍌", "🍇", "🍉"],
    }
    
    category_key = request.category.lower()
    if category_key not in cards_data:
        raise HTTPException(status_code=400, detail="Categoría no válida")
    
    cards = cards_data[category_key]
    grid_size = 4
    
    # Construir la lista de cartas con estado inicial
    card_list = []
    for i, label in enumerate(cards):
        card_list.append({
            "id": i,
            "label": label,
            "flipped": False,
            "matched": False,
        })
    
    # Almacenar estado en Redis
    session_data = {
        "session_id": session_id,
        "grid_size": grid_size,
        "cards": card_list,
        "moves": 0,
        "time_elapsed": 0,
        "exposed": [],
        "matched": [],
    }
    
    redis_client.setex(
        f"gameus:session:{session_id}",
        86400,  # TTL de 24 horas
        json.dumps(session_data),
    )
    
    return {
        "session_id": session_id,
        "grid_size": grid_size,
        "cards": card_list,
    }


@router.post("/flip")
async def flip_card(request: FlipRequest):
    """Voltear una carta por índice."""
    # Obtener estado de sesión de Redis
    key = f"gameus:session:{request.session_id}"
    session_data = redis_client.get(key)
    
    if session_data is None:
        raise HTTPException(status_code=404, detail="Sesión no encontrada")
    
    state = json.loads(session_data)
    cards = state["cards"]
    
    # Validar índice
    if request.index < 0 or request.index >= len(cards):
        raise HTTPException(status_code=400, detail="Índice fuera de rango")
    
    # Si la carta ya está volteada o emparejada, ignorar el clic
    if cards[request.index]["flipped"] or cards[request.index]["matched"]:
        exposed = [c["id"] for c in state["cards"] if c["flipped"] and not c["matched"]]
        return {
            "card_state": "already",
            "matched": False,
            "exposed": exposed,
            "moves": state["moves"],
            "time_elapsed": state["time_elapsed"],
            "matched_count": len(state["matched"]),
        }
    
    # Voltear la carta
    cards[request.index]["flipped"] = True
    
    # Lógica de emparejamiento
    exposed = [c["id"] for c in cards if c["flipped"] and not c["matched"]]
    
    if len(exposed) == 1:
        # Primera carta del turno - sumar movimiento
        state["moves"] = state.get("moves", 0) + 1
    elif len(exposed) == 2:
        # Segunda carta del turno - verificar match
        card1_id = exposed[0]
        card2_id = exposed[1]
        
        card1 = next(c for c in cards if c["id"] == card1_id)
        card2 = next(c for c in cards if c["id"] == card2_id)
        
        if card1["label"] == card2["label"]:
            # ¡Match! Ambas cartas se quedan abiertas permanentemente
            card1["matched"] = True
            card2["matched"] = True
            # Actualizar lista de cartas matcheadas de la sesión
            if card1_id not in state["matched"]:
                state["matched"].append(card1_id)
            if card2_id not in state["matched"]:
                state["matched"].append(card2_id)
        else:
            # No match - volver a cerrar ambas cartas después de un breve delay
            cards[card1_id]["flipped"] = False
            cards[card2_id]["flipped"] = False
    
    state["cards"] = cards
    # Recalcular exposed: cartas volteadas que no estén matcheadas
    state["exposed"] = [c["id"] for c in cards if c["flipped"] and not c["matched"]]
    
    # Guardar estado actualizado en Redis con TTL de 24 horas
    redis_client.setex(
        key,
        86400,
        json.dumps(state),
    )
    
    # Determinar si hubo match para esta jugada
    just_matched = len(exposed) == 2 and \
                   any(c["id"] in state["matched"] for c in cards if c["id"] in [card1_id, card2_id] if True)
    
    return {
        "card_state": "open",
        "matched": len(state["matched"]) > 0,
        "just_matched": len(exposed) == 2 and card1["matched"] and card2["matched"],
        "exposed": state["exposed"],
        "moves": state["moves"],
        "time_elapsed": state["time_elapsed"],
    }


@router.get("/status/{session_id}")
async def game_status(session_id: str):
    """Obtener el estado actual de la sesión."""
    key = f"gameus:session:{session_id}"
    session_data = redis_client.get(key)
    
    if session_data is None:
        raise HTTPException(status_code=404, detail="Sesión no encontrada")
    
    return json.loads(session_data)