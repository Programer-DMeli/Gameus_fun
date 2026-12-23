"""Contratos públicos de exploración y guardado de vocabulario."""
from pydantic import BaseModel, ConfigDict, Field

from app.application.use_cases.vocabulary import CollectionDetail
from app.domain.vocabulary.word import Collection, Word


class CollectionResponse(BaseModel):
    id: str
    title: str
    description: str
    language: str
    level: str
    word_count: int

    @classmethod
    def from_collection(cls, collection: Collection):
        return cls(id=collection.id, title=collection.title, description=collection.description,
                   language=collection.language, level=collection.level, word_count=collection.word_count)


class WordResponse(BaseModel):
    id: str
    collection_id: str
    term: str
    meaning: str
    definition: str
    example: str

    @classmethod
    def from_word(cls, word: Word):
        return cls(id=word.id, collection_id=word.collection_id, term=word.term,
                   meaning=word.meaning, definition=word.definition, example=word.example)


class CollectionDetailResponse(BaseModel):
    collection: CollectionResponse
    words: list[WordResponse]

    @classmethod
    def from_detail(cls, detail: CollectionDetail):
        return cls(collection=CollectionResponse.from_collection(detail.collection),
                   words=[WordResponse.from_word(word) for word in detail.words])


class SaveWordRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    word_id: str = Field(min_length=1, max_length=80)
