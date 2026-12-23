"""Incorpora fechas de resultados nuevos e índices para las consultas personales."""
from sqlalchemy import text


def upgrade(connection):
    connection.execute(text("ALTER TABLE scores ADD COLUMN IF NOT EXISTS completed_at TIMESTAMP WITH TIME ZONE"))
    connection.execute(text("CREATE INDEX IF NOT EXISTS ix_scores_personal_history ON scores (user_id, completed_at)"))
    connection.execute(text("CREATE INDEX IF NOT EXISTS ix_riddle_attempts_personal_history ON riddle_attempts (user_id, completed_at)"))
