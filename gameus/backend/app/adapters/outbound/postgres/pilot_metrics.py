"""Consulta agregada local para el piloto voluntario de Gameus."""
import argparse
import json
from datetime import date

from sqlalchemy import text

from app.db import engine


QUERY = """
WITH participants AS (
    SELECT id FROM users
    WHERE username ~ '^piloto-[a-zA-Z0-9]{3,24}$'
      AND email = lower(username) || '@piloto.example.invalid'
      AND created_at >= :start AND created_at < :end
), completed AS (
    SELECT s.user_id, s.mode, s.completed_at, NULL::boolean AS correct
    FROM scores s JOIN participants p ON p.id = s.user_id
    WHERE s.completed_at >= :start AND s.completed_at < :end
    UNION ALL
    SELECT r.user_id, 'riddle', r.completed_at, r.is_correct
    FROM riddle_attempts r JOIN participants p ON p.id = r.user_id
    WHERE r.completed_at >= :start AND r.completed_at < :end
), visits AS (
    SELECT user_id, count(DISTINCT (completed_at AT TIME ZONE 'UTC')::date) AS days
    FROM completed GROUP BY user_id
)
SELECT
    (SELECT count(*) FROM participants) AS participants,
    count(DISTINCT user_id) AS active_participants,
    (SELECT count(*) FROM visits WHERE days >= 2) AS returning_participants,
    count(*) FILTER (WHERE mode = 'memory') AS memory_games,
    count(*) FILTER (WHERE mode = 'vocabulary') AS vocabulary_games,
    count(*) FILTER (WHERE mode = 'riddle') AS riddles_answered,
    count(*) FILTER (WHERE correct IS TRUE) AS riddles_correct
FROM completed
"""


def aggregate(start: date, end: date) -> dict:
    if end <= start:
        raise ValueError("La fecha final debe ser posterior a la inicial")
    with engine.connect() as connection:
        connection.execute(text("SET TIME ZONE 'UTC'"))
        return dict(connection.execute(text(QUERY), {"start": start, "end": end}).mappings().one())


def main():
    parser = argparse.ArgumentParser(description="Métricas agregadas de participantes voluntarios")
    parser.add_argument("--desde", type=date.fromisoformat, required=True)
    parser.add_argument("--hasta", type=date.fromisoformat, required=True, help="Fecha final exclusiva en UTC")
    args = parser.parse_args()
    print(json.dumps(aggregate(args.desde, args.hasta), indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
