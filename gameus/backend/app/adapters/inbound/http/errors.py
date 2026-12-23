from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from redis.exceptions import RedisError
from sqlalchemy.exc import OperationalError

from app.domain.memory.errors import (
    GameNotCompleted, InvalidCardIndex, InvalidCategory,
    SessionConflict, SessionForbidden, SessionNotFound,
)
from app.domain.riddles.errors import (
    AttemptAlreadyCompleted, AttemptForbidden, AttemptNotFound, InvalidOption, RiddleNotFound,
)
from app.domain.vocabulary.errors import CollectionNotFound, EmptyVocabulary, VocabularyAuthenticationRequired, WordNotFound
from app.domain.accounts.errors import (
    AccountAlreadyExists, InvalidAccount, InvalidCredentials, PasskeyChallengeInvalid,
    PasskeyConflict, PasskeyNotFound, PasskeyVerificationFailed, WeakPassword,
)

ERROR_RESPONSES = {
    InvalidCategory: (400, "Categoría no válida"),
    InvalidCardIndex: (400, "Índice fuera de rango"),
    SessionNotFound: (404, "Sesión no encontrada"),
    SessionForbidden: (403, "No tienes acceso a esta partida"),
    SessionConflict: (409, "La partida cambió. Sincroniza e inténtalo de nuevo"),
    GameNotCompleted: (409, "La partida aún no ha terminado"),
    RiddleNotFound: (404, "Acertijo no encontrado"),
    AttemptNotFound: (404, "Intento no encontrado"),
    AttemptForbidden: (403, "No tienes acceso a este intento"),
    InvalidOption: (400, "Opción de respuesta no válida"),
    AttemptAlreadyCompleted: (409, "El intento ya fue respondido"),
    CollectionNotFound: (404, "Colección no encontrada"),
    WordNotFound: (404, "Palabra no encontrada"),
    VocabularyAuthenticationRequired: (401, "Inicia sesión para acceder a tus palabras guardadas"),
    EmptyVocabulary: (409, "No hay palabras disponibles para repasar"),
    AccountAlreadyExists: (400, "El correo electrónico o el usuario ya está registrado"),
    InvalidAccount: (400, "Completa los datos requeridos"),
    WeakPassword: (400, "La contraseña debe tener al menos 15 caracteres"),
    InvalidCredentials: (401, "Credenciales inválidas"),
    PasskeyNotFound: (404, "Passkey no encontrada"),
    PasskeyConflict: (409, "La credencial ya está registrada"),
    PasskeyChallengeInvalid: (400, "El registro expiró o ya fue utilizado. Inicia otro registro"),
    PasskeyVerificationFailed: (400, "No se pudo verificar la credencial WebAuthn"),
}


async def application_error_handler(request, error):
    status, message = ERROR_RESPONSES[type(error)]
    headers = {"WWW-Authenticate": "Bearer"} if status == 401 else None
    return JSONResponse(status_code=status, content={"detail": message}, headers=headers)


async def storage_error_handler(request, error):
    return JSONResponse(status_code=503, content={"detail": "Servicio de datos no disponible. Inténtalo de nuevo."})


async def validation_error_handler(request, error):
    # Evita devolver contraseñas, credenciales u otros valores recibidos.
    errors = [{field: issue[field] for field in ("loc", "msg", "type")} for issue in error.errors()]
    return JSONResponse(status_code=422, content={"detail": errors})


def register_error_handlers(app):
    for error in ERROR_RESPONSES:
        app.add_exception_handler(error, application_error_handler)
    app.add_exception_handler(RedisError, storage_error_handler)
    app.add_exception_handler(OperationalError, storage_error_handler)
    app.add_exception_handler(RequestValidationError, validation_error_handler)
