"""Endpoints de autenticación JWT para Gameus."""
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import or_
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.auth import (
    create_access_token, decode_token, find_token_user, get_token_from_request,
    hash_password, is_legacy_password, unauthorized, verify_password,
)
from app.db import get_db
from app.models.user import User

router = APIRouter(prefix="/api/auth", tags=["auth"])


class UserCreate(BaseModel):
    email: str = Field(min_length=1)
    password: str = Field(min_length=1)
    username: str = Field(min_length=1, max_length=80)


class UserLogin(BaseModel):
    email: str
    password: str


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"


@router.post("/register", response_model=Token)
def register(user_data: UserCreate, db: Session = Depends(get_db)):
    existing_user = db.query(User).filter(
        or_(User.email == user_data.email, User.username == user_data.username)
    ).first()
    if existing_user:
        raise HTTPException(400, detail="El correo electrónico o el usuario ya está registrado")

    new_user = User(email=user_data.email, username=user_data.username,
                    hashed_password=hash_password(user_data.password))
    db.add(new_user)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(400, detail="El correo electrónico o el usuario ya está registrado")
    return {"access_token": create_access_token({"sub": new_user.email}), "token_type": "bearer"}


@router.post("/login", response_model=Token)
def login(user_data: UserLogin, db: Session = Depends(get_db)):
    user = db.query(User).filter_by(email=user_data.email).first()
    if not user or not user.is_active or not verify_password(user_data.password, user.hashed_password):
        raise unauthorized("Credenciales inválidas")

    if is_legacy_password(user.hashed_password):
        user.hashed_password = hash_password(user_data.password)
        db.commit()
    return {"access_token": create_access_token({"sub": user.email}), "token_type": "bearer"}


@router.get("/me")
def get_current_user(
    token: str = Depends(get_token_from_request),
    db: Session = Depends(get_db),
) -> dict:
    user = find_token_user(token, db)
    token_data = decode_token(token)
    return {"email": user.email, "exp": token_data.exp, "iat": token_data.iat}
