from dataclasses import dataclass


@dataclass(frozen=True)
class Result:
    session_id: str
    category: str
    user: str
    moves: int
    time_seconds: int
    user_id: int | None = None
    id: int | None = None
