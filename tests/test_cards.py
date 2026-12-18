from poker.cards import Deck


def test_deck_has_52_unique_cards():
    deck = Deck()
    assert len(deck.cards) == 52
    assert len(set(deck.cards)) == 52


def test_deal_removes_cards():
    deck = Deck()
    cards = deck.deal(2)
    assert len(cards) == 2
    assert len(deck.cards) == 50
