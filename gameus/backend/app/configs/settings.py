"""Configuración de variables de entorno para Gameus."""

import os
from dotenv import load_dotenv

# Cargar variables de entorno desde el archivo .env
load_dotenv()

# Configuración de la base de datos
DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "postgresql://postgres:password@db:5432/memorygame",
)
if DATABASE_URL.startswith("postgresql://"):
    DATABASE_URL = DATABASE_URL.replace("postgresql://", "postgresql+psycopg2://", 1)

# Configuración de Redis
REDIS_URL = os.getenv("REDIS_URL", "redis://redis:6379/0")

# Configuración de seguridad
SECRET_KEY = os.getenv("SECRET_KEY", "cambiar-por-clave-segura")
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "30"))

# URL del frontend
FRONTEND_URL = os.getenv("FRONTEND_URL", "http://localhost:5173")