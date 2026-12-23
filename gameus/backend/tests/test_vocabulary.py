"""Pruebas del catálogo, las parejas y la biblioteca sin infraestructura."""
import unittest
from dataclasses import replace

from app.application.use_cases.memory import MemoryGames
from app.application.use_cases.scores import MemoryScores
from app.application.use_cases.vocabulary import Vocabulary, VocabularyGames
from app.domain.memory.game import Card, Game, Pair
from app.domain.vocabulary.catalog import COLLECTIONS, WORDS
from app.domain.vocabulary.errors import CollectionNotFound, EmptyVocabulary, VocabularyAuthenticationRequired, WordNotFound
from test_memory import InMemoryResults, InMemorySessions


class InMemoryVocabulary:
    def collections(self):
        return [replace(collection, word_count=len(self.words(collection.id))) for collection in COLLECTIONS]

    def find_collection(self, collection_id):
        return next((collection for collection in self.collections() if collection.id == collection_id), None)

    def words(self, collection_id):
        return [word for word in WORDS if word.collection_id == collection_id]

    def find_word(self, word_id):
        return next((word for word in WORDS if word.id == word_id), None)


class InMemorySavedWords:
    def __init__(self):
        self.saved = set()

    def list(self, user_id):
        return [word for word in WORDS if (user_id, word.id) in self.saved]

    def save(self, user_id, word_id):
        self.saved.add((user_id, word_id))

    def remove(self, user_id, word_id):
        self.saved.discard((user_id, word_id))


class VocabularyTest(unittest.TestCase):
    def setUp(self):
        self.now = 100
        self.vocabulary = Vocabulary(InMemoryVocabulary(), InMemorySavedWords())
        self.games = MemoryGames(InMemorySessions(), lambda: self.now)
        self.practice = VocabularyGames(self.vocabulary, self.games)

    def test_catalog_and_saved_account(self):
        collections = self.vocabulary.collections()
        self.assertEqual(len(collections), 3)
        self.assertEqual({collection.language for collection in collections}, {"es", "en"})
        self.assertTrue(all(collection.word_count == 6 for collection in collections))
        self.assertEqual(len({word.id for word in WORDS}), 18)
        word = self.vocabulary.word("es-efimero")
        self.assertTrue(word.definition and word.example)
        with self.assertRaises(VocabularyAuthenticationRequired):
            self.vocabulary.save(word.id, None)
        with self.assertRaises(WordNotFound):
            self.vocabulary.save("desconocida", 1)
        self.assertEqual(self.vocabulary.save(word.id, 1), word)
        self.vocabulary.save(word.id, 1)
        self.assertEqual(self.vocabulary.saved(1), [word])
        self.assertEqual(self.vocabulary.saved(2), [])
        self.vocabulary.remove(word.id, 1)
        self.vocabulary.remove(word.id, 1)
        self.assertEqual(self.vocabulary.saved(1), [])

    def test_pair_identity_and_legacy_cards(self):
        pairs = [Pair("a", "Igual", "Definición A"), Pair("b", "Igual", "Definición B")]
        game = Game.start_pairs("semantic", "test", pairs, self.now, mode="vocabulary")
        first, other = [card for card in game.cards if card.label == "Igual"]
        game.flip(first.id, self.now)
        game.flip(other.id, self.now)
        self.assertFalse(first.matched)
        self.assertEqual(game.moves, 1)
        self.now += 1
        game.hide_expired_cards(self.now)
        match = next(card for card in game.cards if card.pair_id == first.pair_id and card.id != first.id)
        game.flip(first.id, self.now)
        game.flip(match.id, self.now)
        self.assertTrue(match.matched)
        self.assertEqual(game.matched_word_ids, (first.pair_id,))

        legacy = Game("legacy", "frutas", [Card(0, "🍎"), Card(1, "🍎")], self.now)
        legacy.flip(0, self.now)
        legacy.flip(1, self.now)
        self.assertTrue(legacy.completed)
        self.assertEqual(legacy.mode, "memory")

    def test_practice_and_result(self):
        with self.assertRaises(CollectionNotFound):
            self.practice.start("desconocida")
        with self.assertRaises(VocabularyAuthenticationRequired):
            self.practice.start("saved")
        with self.assertRaises(EmptyVocabulary):
            self.practice.start("saved", 1)

        word = self.vocabulary.save("es-efimero", 1)
        game = self.practice.start("saved", 1)
        self.assertEqual(game.mode, "vocabulary")
        self.assertEqual({card.label for card in game.cards}, {word.term, word.meaning})
        self.assertEqual({card.pair_id for card in game.cards}, {word.id})
        self.games.flip_card(game.session_id, 0, 1)
        self.now += 3
        game = self.games.flip_card(game.session_id, 1, 1)
        self.assertTrue(game.completed)

        scores = MemoryScores(self.games, InMemoryResults())
        result = scores.record(game.session_id, "test", 1)
        self.assertEqual(result.mode, "vocabulary")
        self.assertEqual(result.word_ids, (word.id,))
        self.assertEqual(result.moves, 1)
        self.assertEqual(result.time_seconds, 3)
        self.assertEqual(scores.record(game.session_id, "otro alias", 1), result)


if __name__ == "__main__":
    unittest.main(verbosity=2)
