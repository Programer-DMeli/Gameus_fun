"""Punto de entrada de FastAPI para la aplicación Gameus."""

from fastapi import FastAPI

app = FastAPI(
    title="Gameus",
    description="Aplicación web de memoria para jugadores",
    version="1.0.0",
)


@app.get("/")
async def root():
    {"message": "Bienvenido a la API de Gameus"}