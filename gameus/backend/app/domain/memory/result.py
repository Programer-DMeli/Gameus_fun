from dataclasses import dataclass
from datetime import datetime


@dataclass(frozen=True)
class Result:
    session_id: str
    category: str
    user: str
    moves: int
    time_seconds: int
    user_id: int | None = None
    id: int | None = None
    mode: str = "memory"
    word_ids: tuple[str, ...] = ()
    completed_at: datetime | None = None
