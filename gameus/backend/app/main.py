"""Punto de entrada de FastAPI para la aplicación Gameus."""

from fastapi import FastAPI
from sqlalchemy import text

from app.adapters.inbound.http.dependencies import redis_client
from app.adapters.inbound.http.errors import register_error_handlers
from app.adapters.outbound.postgres.migrations.v001_score_owner import upgrade
from app.db import Base, engine
from app.models.score import Score
from app.models.user import User

#Importación de routers para las rutas de la API
from app.routes.auth import router as auth_router
from app.routes.categories import router as categories_router
from app.routes.game import router as game_router
from app.routes.scores import router as scores_router

app = FastAPI(
    title="Gameus API", version="1.0.0", description="API para la aplicación web de memoria Gameus"
)

app.include_router(auth_router, tags=["Authentication"])
app.include_router(categories_router, tags=["Categories"])
app.include_router(game_router)
app.include_router(scores_router)
register_error_handlers(app)


@app.on_event("startup")
def initialize_database():
    with engine.begin() as connection:
        Base.metadata.create_all(bind=connection)
        upgrade(connection)


@app.get("/health")
def health():
    with engine.connect() as connection:
        connection.execute(text("SELECT 1"))
    redis_client.ping()
    return {"status": "healthy"}


@app.get("/")

async def root():
    return {"message": "Bienvenido a la API de Gameus"}
