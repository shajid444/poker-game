"""Deterministic five-to-seven card poker hand evaluation."""

from collections import Counter
from itertools import combinations

from .cards import Card


HAND_NAMES = (
    "High Card", "One Pair", "Two Pair", "Three of a Kind", "Straight",
    "Flush", "Full House", "Four of a Kind", "Straight Flush", "Royal Flush",
)


def evaluate_cards(cards: list[Card]) -> tuple[tuple[int, ...], str]:
    """Evaluate the best five-card poker hand from 5--7 cards.

    The first element is a lexicographic tuple used for comparisons. The second
    element is the beginner-friendly name of the ranked hand.
    """
    if len(cards) < 5:
        raise ValueError("At least five cards are required")

    best: tuple[tuple[int, ...], str] | None = None
    for hand in combinations(cards, 5):
        score = _evaluate_five(list(hand))
        if best is None or score[0] > best[0]:
            best = score
    if best is None:
        raise ValueError("Could not evaluate hand")
    return best


def _evaluate_five(cards: list[Card]) -> tuple[tuple[int, ...], str]:
    ranks = sorted((card.rank for card in cards), reverse=True)
    counts = Counter(ranks)
    groups = sorted(((count, rank) for rank, count in counts.items()), reverse=True)
    flush = len({card.suit for card in cards}) == 1

    unique = sorted(set(ranks), reverse=True)
    straight_high = 0
    if len(unique) == 5:
        if unique == [14, 5, 4, 3, 2]:
            straight_high = 5
        elif unique[0] - unique[4] == 4:
            straight_high = unique[0]

    if straight_high:
        if flush:
            name = "Royal Flush" if straight_high == 14 else "Straight Flush"
            category = 9 if straight_high == 14 else 8
            return (category, straight_high), name

    if groups[0][0] == 4:
        four = groups[0][1]
        kicker = max(rank for rank in ranks if rank != four)
        return (7, four, kicker), "Four of a Kind"

    if sorted(counts.values()) == [2, 3]:
        triple = max(rank for rank, count in counts.items() if count == 3)
        pair = max(rank for rank, count in counts.items() if count == 2)
        return (6, triple, pair), "Full House"

    if flush:
        return (5, *ranks), "Flush"

    if straight_high:
        return (4, straight_high), "Straight"

    if groups[0][0] == 3:
        triple = groups[0][1]
        kickers = sorted((rank for rank in ranks if rank != triple), reverse=True)
        return (3, triple, *kickers), "Three of a Kind"

    pairs = sorted((rank for rank, count in counts.items() if count == 2), reverse=True)
    if len(pairs) >= 2:
        kickers = sorted((rank for rank in ranks if rank not in pairs), reverse=True)
        return (2, pairs[0], pairs[1], *kickers), "Two Pair"

    if len(pairs) == 1:
        pair = pairs[0]
        kickers = sorted((rank for rank in ranks if rank != pair), reverse=True)
        return (1, pair, *kickers), "One Pair"

    return (0, *ranks), "High Card"
