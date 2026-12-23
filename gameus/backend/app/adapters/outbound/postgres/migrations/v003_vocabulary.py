"""Añade el modo de juego a los resultados y siembra el catálogo de vocabulario."""
from dataclasses import asdict

from sqlalchemy import text
from sqlalchemy.dialects.postgresql import insert

from app.domain.vocabulary.catalog import COLLECTIONS, WORDS
from app.models.vocabulary import VocabularyCollection, VocabularyWord


def upgrade(connection):
    connection.execute(text("ALTER TABLE scores ADD COLUMN IF NOT EXISTS mode VARCHAR(20) NOT NULL DEFAULT 'memory'"))
    connection.execute(text("ALTER TABLE scores ADD COLUMN IF NOT EXISTS word_ids JSON NOT NULL DEFAULT '[]'"))

    collections = [asdict(collection) for collection in COLLECTIONS]
    for collection in collections:
        collection.pop("word_count")
    connection.execute(insert(VocabularyCollection).values(collections).on_conflict_do_nothing(
        index_elements=[VocabularyCollection.id],
    ))
    connection.execute(insert(VocabularyWord).values([asdict(word) for word in WORDS]).on_conflict_do_nothing(
        index_elements=[VocabularyWord.id],
    ))
