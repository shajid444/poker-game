from poker.cards import Card, Suit
from poker.hand_evaluator import evaluate_cards


def c(rank, suit=Suit.SPADES):
    return Card(rank, suit)


def test_all_category_values_and_ace_low_straight():
    categories = {
        "high": [c(14), c(11), c(9), c(7), c(3, Suit.HEARTS)],
        "pair": [c(10), c(10, Suit.HEARTS), c(14), c(7), c(3, Suit.CLUBS)],
        "two": [c(9), c(9, Suit.HEARTS), c(5), c(5, Suit.CLUBS), c(14)],
        "trips": [c(8), c(8, Suit.HEARTS), c(8, Suit.CLUBS), c(14), c(2)],
        "straight": [c(10), c(9, Suit.HEARTS), c(8, Suit.CLUBS), c(7), c(6, Suit.DIAMONDS)],
        "flush": [c(14), c(11), c(8), c(4), c(2)],
        "full": [c(7), c(7, Suit.HEARTS), c(7, Suit.CLUBS), c(3), c(3, Suit.DIAMONDS)],
        "quads": [c(6), c(6, Suit.HEARTS), c(6, Suit.CLUBS), c(6, Suit.DIAMONDS), c(14)],
        "straight_flush": [c(9), c(8, Suit.SPADES), c(7, Suit.SPADES), c(6, Suit.SPADES), c(5, Suit.SPADES)],
    }
    assert evaluate_cards(categories["high"])[0][0] == 0
    assert evaluate_cards(categories["pair"])[0][0] == 1
    assert evaluate_cards(categories["two"])[0][0] == 2
    assert evaluate_cards(categories["trips"])[0][0] == 3
    assert evaluate_cards(categories["straight"])[0][0] == 4
    assert evaluate_cards(categories["flush"])[0][0] == 5
    assert evaluate_cards(categories["full"])[0][0] == 6
    assert evaluate_cards(categories["quads"])[0][0] == 7
    assert evaluate_cards(categories["straight_flush"])[0][0] == 8


def test_ace_low_straight():
    cards = [c(14), c(2), c(3, Suit.HEARTS), c(4, Suit.CLUBS), c(5, Suit.DIAMONDS)]
    score, name = evaluate_cards(cards)
    assert score == (4, 5)
    assert name == "Straight"


def test_royal_flush_is_top_category():
    cards = [Card(r, Suit.SPADES) for r in (10, 11, 12, 13, 14)]
    score, name = evaluate_cards(cards)
    assert score[0] == 9
    assert name == "Royal Flush"


def test_tie_breakers_compare_kickers():
    low = [c(10), c(10, Suit.HEARTS), c(9), c(7), c(2, Suit.CLUBS)]
    high = [c(10), c(10, Suit.HEARTS), c(9), c(8), c(2, Suit.CLUBS)]
    assert evaluate_cards(high)[0] > evaluate_cards(low)[0]
