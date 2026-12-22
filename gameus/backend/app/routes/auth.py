"""Endpoints de autenticación JWT para Gameus."""

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from sqlalchemy.orm import Session

from backend.app.auth import create_access_token, decode_token, get_token_from_request
from backend.app.configs.settings import SECRET_KEY, ALGORITHM, ACCESS_TOKEN_EXPIRE_MINUTES
from backend.app.db.database import get_db  # Se creará después
from backend.app.models.base import User  # Se creará después

router = APIRouter(prefix="/api/auth", tags=["auth"])


class UserCreate(BaseModel):
    """Esquema para crear un usuario."""
    email: str
    password: str
    username: str


class UserLogin(BaseModel):
    """Esquema para iniciar sesión."""
    email: str
    password: str


class Token(BaseModel):
    """Respuesta de token de acceso."""
    access_token: str
    token_type: str = "bearer"


@router.post("/register", response_model=Token)
async def register(user_data: UserCreate, db: Session = Depends(get_db)):
    """Registrar un nuevo usuario."""
    # Verificar si el usuario ya existe
    existing_user = db.query(User).filter(User.email == user_data.email).first()
    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="El correo electrónico ya está registrado",
        )
    
    # Crear nuevo usuario (hash de contraseña en implementación real)
    new_user = User(
        id=str(uuid.uuid4()),
        email=user_data.email,
        password=user_data.password,  # En producción: hashed password
        username=user_data.username,
    )
    db.add(new_user)
    db.commit()
    db.refresh(new_user)
    
    # Generar token de acceso
    access_token = create_access_token(data={"sub": new_user.email})
    return {"access_token": access_token, "token_type": "bearer"}


@router.post("/login", response_model=Token)
async def login(user_data: UserLogin, db: Session = Depends(get_db)):
    """Iniciar sesión y obtener token de acceso."""
    # Buscar usuario por correo
    user = db.query(User).filter(User.email == user_data.email).first()
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Credenciales inválidas",
        )
    
    # Verificar contraseña (en producción: comparar hash)
    if user.password != user_data.password:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Credenciales inválidas",
        )
    
    # Generar token de acceso
    access_token = create_access_token(data={"sub": user.email})
    return {"access_token": access_token, "token_type": "bearer"}


@router.get("/me")
async def get_current_user(
    token: str = Depends(get_token_from_request),
) -> dict:
    """Obtener información del usuario actual."""
    token_data = decode_token(token)
    
    # Aquí se could query the user from DB using token_data.sub
    # Por simplicidad, retornamos los datos del token
    return {
        "email": token_data.sub,
        "exp": token_data.exp,
        "iat": token_data.iat,
    }