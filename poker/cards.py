"""Card and 52-card deck primitives for the poker simulator."""

from dataclasses import dataclass
from enum import Enum
from random import Random


class Suit(str, Enum):
    CLUBS = "♣"
    DIAMONDS = "♦"
    HEARTS = "♥"
    SPADES = "♠"


RANK_NAMES = {2: "2", 3: "3", 4: "4", 5: "5", 6: "6", 7: "7", 8: "8",
              9: "9", 10: "10", 11: "J", 12: "Q", 13: "K", 14: "A"}


@dataclass(frozen=True)
class Card:
    rank: int
    suit: Suit

    def __str__(self) -> str:
        return f"{RANK_NAMES[self.rank]}{self.suit.value}"


class Deck:
    """A standard 52-card deck. It can be shuffled and dealt."""

    def __init__(self, random: Random | None = None) -> None:
        self.random = random or Random()
        self.cards = [Card(rank, suit) for suit in Suit for rank in range(2, 15)]

    def shuffle(self) -> None:
        self.random.shuffle(self.cards)

    def deal(self, count: int = 1) -> list[Card]:
        if count > len(self.cards):
            raise ValueError("Cannot deal more cards than remain in the deck")
        return [self.cards.pop() for _ in range(count)]

    def remaining_cards(self) -> list[Card]:
        return list(self.cards)
