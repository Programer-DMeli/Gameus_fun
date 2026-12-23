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

    @property
    def visible_label(self) -> str | None:
        return self.label if self.flipped or self.matched else None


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

    @classmethod
    def start(cls, session_id, category, labels, now, user_id=None):
        deck = list(labels) * 2
        random.shuffle(deck)
        cards = [Card(id=index, label=label) for index, label in enumerate(deck)]
        return cls(session_id, category, cards, now, user_id=user_id)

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
        if exposed[0].label == exposed[1].label:
            for card in exposed:
                card.matched = True
            if all(card.matched for card in self.cards):
                self.finished_at = now
        else:
            self.hide_at = now + 1

    def elapsed_seconds(self, now: float) -> int:
        end = self.finished_at if self.finished_at is not None else now
        return max(0, int(end - self.started_at))

    def hide_after_ms(self, now: float) -> int:
        if self.hide_at is None:
            return 0
        # Mantener el bloqueo hasta que haya pasado el intervalo completo.
        return max(1, math.ceil((self.hide_at - now) * 1000))
