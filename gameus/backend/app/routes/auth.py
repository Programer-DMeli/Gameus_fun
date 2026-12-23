"""Adaptador HTTP de registro, sesión y consulta de identidad."""
from datetime import datetime

from fastapi import APIRouter, Depends, Request, Response
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.adapters.inbound.http.dependencies import get_accounts
from app.adapters.inbound.http.auth_limits import limit_login, limit_registration
from app.application.use_cases.accounts import Accounts
from app.auth import create_user_token, decode_token, find_token_user, get_token_from_request, revoke_access_token
from app.db import get_db

router = APIRouter(prefix="/api/auth", tags=["auth"])


class UserCreate(BaseModel):
    email: str = Field(min_length=3, max_length=254, pattern=r"^[^@\s]+@[^@\s]+$")
    password: str = Field(min_length=1, max_length=1024)
    username: str = Field(min_length=1, max_length=80)


class UserLogin(BaseModel):
    email: str = Field(max_length=254)
    password: str = Field(max_length=1024)


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"


class Identity(BaseModel):
    id: int
    username: str
    email: str
    exp: datetime
    iat: datetime


@router.post("/register", response_model=Token)
def register(user_data: UserCreate, request: Request, accounts: Accounts = Depends(get_accounts)):
    limit_registration(request)
    account = accounts.register(user_data.email, user_data.username, user_data.password)
    return Token(access_token=create_user_token(account.id))


@router.post("/login", response_model=Token)
def login(user_data: UserLogin, request: Request, accounts: Accounts = Depends(get_accounts)):
    limit_login(request, user_data.email)
    account = accounts.login(user_data.email, user_data.password)
    return Token(access_token=create_user_token(account.id))


@router.get("/me", response_model=Identity)
def get_current_user(token: str = Depends(get_token_from_request), db: Session = Depends(get_db)):
    user = find_token_user(token, db)
    token_data = decode_token(token)
    return Identity(id=user.id, username=user.username, email=user.email, exp=token_data.exp, iat=token_data.iat)


@router.post("/logout", status_code=204, response_class=Response)
def logout(token: str = Depends(get_token_from_request)):
    revoke_access_token(token)
    return Response(status_code=204)
