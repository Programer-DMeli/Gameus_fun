"""Amplía los resultados existentes con una referencia opcional al usuario."""
from sqlalchemy import text


def upgrade(connection):
    connection.execute(text(
        "ALTER TABLE scores ADD COLUMN IF NOT EXISTS user_id INTEGER REFERENCES users(id)"
    ))
