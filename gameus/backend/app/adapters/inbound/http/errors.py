from fastapi.responses import JSONResponse
from redis.exceptions import RedisError
from sqlalchemy.exc import OperationalError

from app.domain.memory.errors import (
    GameNotCompleted, InvalidCardIndex, InvalidCategory,
    SessionConflict, SessionForbidden, SessionNotFound,
)

ERROR_RESPONSES = {
    InvalidCategory: (400, "Categoría no válida"),
    InvalidCardIndex: (400, "Índice fuera de rango"),
    SessionNotFound: (404, "Sesión no encontrada"),
    SessionForbidden: (403, "No tienes acceso a esta partida"),
    SessionConflict: (409, "La partida cambió. Sincroniza e inténtalo de nuevo"),
    GameNotCompleted: (409, "La partida aún no ha terminado"),
}


async def memory_error_handler(request, error):
    status, message = ERROR_RESPONSES[type(error)]
    return JSONResponse(status_code=status, content={"detail": message})


async def storage_error_handler(request, error):
    return JSONResponse(status_code=503, content={"detail": "Servicio de datos no disponible. Inténtalo de nuevo."})


def register_error_handlers(app):
    for error in ERROR_RESPONSES:
        app.add_exception_handler(error, memory_error_handler)
    app.add_exception_handler(RedisError, storage_error_handler)
    app.add_exception_handler(OperationalError, storage_error_handler)
