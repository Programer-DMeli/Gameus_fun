"""Entidades del catálogo y las asociaciones semánticas."""
from dataclasses import dataclass


@dataclass(frozen=True)
class Collection:
    id: str
    title: str
    description: str
    language: str
    level: str
    word_count: int = 0


@dataclass(frozen=True)
class Word:
    id: str
    collection_id: str
    term: str
    meaning: str
    definition: str
    example: str
