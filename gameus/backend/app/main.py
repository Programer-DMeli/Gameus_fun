"""Punto de entrada de FastAPI para la aplicación Gameus."""

from fastapi import FastAPI
from sqlalchemy import text

from app.adapters.inbound.http.dependencies import redis_client
from app.adapters.inbound.http.errors import register_error_handlers
from app.adapters.outbound.postgres.migrations import v001_score_owner, v002_riddles, v003_vocabulary, v004_progress, v005_hash_legacy_passwords
from app.db import Base, engine
from app.models.score import Score
from app.models.user import User
from app.models.riddle import RiddleAttempt, RiddleContent
from app.models.passkey import PasskeyCredential
from app.models.vocabulary import SavedWord, VocabularyCollection, VocabularyWord

#Importación de routers para las rutas de la API
from app.routes.auth import router as auth_router
from app.routes.categories import router as categories_router
from app.routes.game import router as game_router
from app.routes.progress import router as progress_router
from app.routes.passkeys import router as passkeys_router
from app.routes.riddles import router as riddles_router
from app.routes.scores import router as scores_router
from app.routes.vocabulary import router as vocabulary_router

app = FastAPI(
    title="Gameus API", version="1.0.0", description="API para los juegos de microaprendizaje de Gameus"
)

app.include_router(auth_router, tags=["Authentication"])
app.include_router(categories_router, tags=["Categories"])
app.include_router(game_router)
app.include_router(scores_router)
app.include_router(riddles_router)
app.include_router(vocabulary_router)
app.include_router(progress_router)
app.include_router(passkeys_router)
register_error_handlers(app)


@app.on_event("startup")
def initialize_database():
    with engine.begin() as connection:
        Base.metadata.create_all(bind=connection)
        v001_score_owner.upgrade(connection)
        v002_riddles.upgrade(connection)
        v003_vocabulary.upgrade(connection)
        v004_progress.upgrade(connection)
        v005_hash_legacy_passwords.upgrade(connection)


@app.middleware("http")
async def protect_api_responses(request, call_next):
    response = await call_next(request)
    if request.url.path.startswith("/api/"):
        response.headers["Cache-Control"] = "no-store"
        response.headers["X-Content-Type-Options"] = "nosniff"
    return response


@app.get("/health")
def health():
    with engine.connect() as connection:
        connection.execute(text("SELECT 1"))
    redis_client.ping()
    return {"status": "healthy"}


@app.get("/")

async def root():
    return {"message": "Bienvenido a la API de Gameus"}
