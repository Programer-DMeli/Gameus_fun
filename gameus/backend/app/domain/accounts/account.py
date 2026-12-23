from dataclasses import dataclass


@dataclass(frozen=True)
class Account:
    id: int
    username: str
    email: str
    password_hash: str
    is_active: bool
