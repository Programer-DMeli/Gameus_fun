"""Protege las contraseñas de las cuentas anteriores sin alterar su acceso."""
from sqlalchemy import text

from app.adapters.outbound.security.passwords import hash_password


def upgrade(connection):
    rows = connection.execute(text(
        "SELECT id, hashed_password FROM users "
        "WHERE NOT starts_with(hashed_password, 'pbkdf2_sha256$') FOR UPDATE"
    )).all()
    for user_id, password in rows:
        connection.execute(
            text("UPDATE users SET hashed_password = :password_hash WHERE id = :user_id"),
            {"password_hash": hash_password(password), "user_id": user_id},
        )
