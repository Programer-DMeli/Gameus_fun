"""Exploración, guardado y práctica de asociaciones semánticas."""
import random
from dataclasses import dataclass

from app.application.ports.vocabulary import SavedWordsRepository, VocabularyRepository
from app.application.use_cases.memory import MemoryGames
from app.domain.memory.game import Game, Pair
from app.domain.vocabulary.errors import (
    CollectionNotFound, EmptyVocabulary, VocabularyAuthenticationRequired, WordNotFound,
)
from app.domain.vocabulary.word import Collection, Word


@dataclass(frozen=True)
class CollectionDetail:
    collection: Collection
    words: list[Word]


class Vocabulary:
    def __init__(self, catalog: VocabularyRepository, saved_words: SavedWordsRepository):
        self.catalog = catalog
        self.saved_words = saved_words

    @staticmethod
    def require_user(user_id: int | None) -> int:
        if user_id is None:
            raise VocabularyAuthenticationRequired()
        return user_id

    def collections(self) -> list[Collection]:
        return self.catalog.collections()

    def collection(self, collection_id: str) -> CollectionDetail:
        collection = self.catalog.find_collection(collection_id)
        if collection is None:
            raise CollectionNotFound()
        return CollectionDetail(collection, self.catalog.words(collection_id))

    def word(self, word_id: str) -> Word:
        word = self.catalog.find_word(word_id)
        if word is None:
            raise WordNotFound()
        return word

    def saved(self, user_id: int | None) -> list[Word]:
        return self.saved_words.list(self.require_user(user_id))

    def save(self, word_id: str, user_id: int | None) -> Word:
        owner_id = self.require_user(user_id)
        word = self.word(word_id)
        self.saved_words.save(owner_id, word.id)
        return word

    def remove(self, word_id: str, user_id: int | None):
        owner_id = self.require_user(user_id)
        self.word(word_id)
        self.saved_words.remove(owner_id, word_id)


class VocabularyGames:
    def __init__(self, vocabulary: Vocabulary, games: MemoryGames):
        self.vocabulary = vocabulary
        self.games = games

    def start(self, category: str, user_id: int | None = None) -> Game:
        words = (self.vocabulary.saved(user_id) if category == "saved"
                 else self.vocabulary.collection(category).words)
        if not words:
            raise EmptyVocabulary()
        chosen = random.sample(words, min(6, len(words)))
        pairs = [Pair(word.id, word.term, word.meaning, "word", "meaning") for word in chosen]
        return self.games.start_vocabulary(category, pairs, user_id)
