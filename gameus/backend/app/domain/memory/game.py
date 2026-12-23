"""Entidades y reglas de emparejamiento independientes de la infraestructura."""
import math
import random
from dataclasses import dataclass

from app.domain.memory.errors import InvalidCardIndex, SessionForbidden


@dataclass
class Card:
    id: int
    label: str
    flipped: bool = False
    matched: bool = False
    pair_id: str | None = None
    kind: str | None = None

    @property
    def visible_label(self) -> str | None:
        return self.label if self.flipped or self.matched else None

    @property
    def pair_key(self) -> str:
        # Las sesiones antiguas de memoria guardaban únicamente la etiqueta.
        return self.pair_id if self.pair_id is not None else self.label


@dataclass(frozen=True)
class Pair:
    id: str
    first_label: str
    second_label: str
    first_kind: str | None = None
    second_kind: str | None = None


@dataclass
class Game:
    session_id: str
    category: str
    cards: list[Card]
    started_at: float
    moves: int = 0
    finished_at: float | None = None
    hide_at: float | None = None
    user_id: int | None = None
    mode: str = "memory"

    @classmethod
    def start(cls, session_id, category, labels, now, user_id=None):
        pairs = [Pair(label, label, label) for label in labels]
        return cls.start_pairs(session_id, category, pairs, now, user_id)

    @classmethod
    def start_pairs(cls, session_id, category, pairs, now, user_id=None, mode="memory"):
        deck = []
        for pair in pairs:
            deck.extend([
                (pair.id, pair.first_label, pair.first_kind),
                (pair.id, pair.second_label, pair.second_kind),
            ])
        random.shuffle(deck)
        cards = [Card(id=index, label=label, pair_id=pair_id, kind=kind)
                 for index, (pair_id, label, kind) in enumerate(deck)]
        return cls(session_id, category, cards, now, user_id=user_id, mode=mode)

    @property
    def completed(self) -> bool:
        return self.finished_at is not None and all(card.matched for card in self.cards)

    def authorize(self, user_id: int | None):
        if self.user_id is not None and self.user_id != user_id:
            raise SessionForbidden()

    def hide_expired_cards(self, now: float):
        if self.hide_at is not None and now >= self.hide_at:
            for card in self.cards:
                if not card.matched:
                    card.flipped = False
            self.hide_at = None

    def flip(self, index: int, now: float):
        if not 0 <= index < len(self.cards):
            raise InvalidCardIndex()

        self.hide_expired_cards(now)
        card = self.cards[index]
        if self.hide_at is not None or card.flipped or card.matched or self.completed:
            return

        card.flipped = True
        exposed = [card for card in self.cards if card.flipped and not card.matched]
        if len(exposed) != 2:
            return

        self.moves += 1
        if exposed[0].pair_key == exposed[1].pair_key:
            for card in exposed:
                card.matched = True
            if all(card.matched for card in self.cards):
                self.finished_at = now
        else:
            self.hide_at = now + 1

    @property
    def matched_word_ids(self) -> tuple[str, ...]:
        if self.mode != "vocabulary":
            return ()
        return tuple(sorted({card.pair_id for card in self.cards if card.matched and card.pair_id is not None}))

    def elapsed_seconds(self, now: float) -> int:
        end = self.finished_at if self.finished_at is not None else now
        return max(0, int(end - self.started_at))

    def hide_after_ms(self, now: float) -> int:
        if self.hide_at is None:
            return 0
        # Mantener el bloqueo hasta que haya pasado el intervalo completo.
        return max(1, math.ceil((self.hide_at - now) * 1000))
