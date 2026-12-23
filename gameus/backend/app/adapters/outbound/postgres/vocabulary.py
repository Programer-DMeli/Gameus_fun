"""Adaptadores SQLAlchemy del catálogo y la biblioteca personal."""
from sqlalchemy import func
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.domain.vocabulary.word import Collection, Word
from app.models.vocabulary import SavedWord, VocabularyCollection, VocabularyWord


def to_word(row: VocabularyWord) -> Word:
    return Word(id=row.id, collection_id=row.collection_id, term=row.term,
                meaning=row.meaning, definition=row.definition, example=row.example)


class PostgresVocabulary:
    def __init__(self, db: Session):
        self.db = db

    def _collection_query(self):
        return (self.db.query(VocabularyCollection, func.count(VocabularyWord.id))
                .outerjoin(VocabularyWord, VocabularyCollection.id == VocabularyWord.collection_id)
                .group_by(VocabularyCollection.id))

    @staticmethod
    def to_collection(row: VocabularyCollection, count: int) -> Collection:
        return Collection(id=row.id, title=row.title, description=row.description,
                          language=row.language, level=row.level, word_count=count)

    def collections(self) -> list[Collection]:
        rows = (self._collection_query().order_by(VocabularyCollection.language.desc(),
                VocabularyCollection.level, VocabularyCollection.id).all())
        return [self.to_collection(row, count) for row, count in rows]

    def find_collection(self, collection_id: str) -> Collection | None:
        result = self._collection_query().filter(VocabularyCollection.id == collection_id).one_or_none()
        return self.to_collection(*result) if result is not None else None

    def words(self, collection_id: str) -> list[Word]:
        rows = self.db.query(VocabularyWord).filter_by(collection_id=collection_id).order_by(VocabularyWord.id).all()
        return [to_word(row) for row in rows]

    def find_word(self, word_id: str) -> Word | None:
        row = self.db.get(VocabularyWord, word_id)
        return to_word(row) if row is not None else None


class PostgresSavedWords:
    def __init__(self, db: Session):
        self.db = db

    def list(self, user_id: int) -> list[Word]:
        rows = (self.db.query(VocabularyWord)
                .join(SavedWord, SavedWord.word_id == VocabularyWord.id)
                .filter(SavedWord.user_id == user_id)
                .order_by(SavedWord.saved_at.desc(), VocabularyWord.id).all())
        return [to_word(row) for row in rows]

    def save(self, user_id: int, word_id: str):
        statement = insert(SavedWord).values(user_id=user_id, word_id=word_id).on_conflict_do_nothing(
            index_elements=[SavedWord.user_id, SavedWord.word_id],
        )
        self.db.execute(statement)
        self.db.commit()

    def remove(self, user_id: int, word_id: str):
        self.db.query(SavedWord).filter_by(user_id=user_id, word_id=word_id).delete()
        self.db.commit()
