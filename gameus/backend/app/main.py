"""Punto de entrada de FastAPI para la aplicación Gameus."""

from fastapi import FastAPI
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


@app.get("/")

async def root():
    return {"message": "Bienvenido a la API de Gameus"}