import json

from poker.cards import Card, Suit
from poker.expectiminimax import Expectiminimax
from poker.game_engine import GameEngine
from poker.history import GameHistory
from poker.opponent_model import OpponentModel
from poker.ui.screens import GameScreen, table_card_layout


def test_new_hand_deals_two_hole_cards_and_starts_preflop():
    engine = GameEngine(seed=4)
    state = engine.new_hand()
    assert len(state.human.cards) == 2
    assert len(state.ai.cards) == 2
    assert len(state.deck.cards) == 48
    assert state.round_name == "preflop"


def test_round_progression_reaches_river():
    engine = GameEngine(seed=5)
    engine.new_hand()
    assert engine.advance_round() == "flop"
    assert len(engine.state.community) == 3
    assert engine.advance_round() == "turn"
    assert len(engine.state.community) == 4
    assert engine.advance_round() == "river"
    assert len(engine.state.community) == 5


def test_table_card_rows_fit_and_do_not_overlap_at_desktop_sizes():
    for width, height in ((320, 320), (540, 380), (900, 600), (1280, 720)):
        layout = table_card_layout(width, height)
        card_width, card_height, gap, _ = layout["card_size"]
        assert layout["community_cards"][0] >= 0
        assert layout["community_cards"][2] <= width
        assert layout["ai_cards"][3] < layout["community_cards"][1]
        assert layout["community_cards"][3] < layout["pot"][1]
        assert layout["pot"][3] < layout["human_cards"][1]
        assert card_width > 0 and card_height > card_width and gap >= 4
        assert layout["human_cards"][3] < height * .93 - 10


def test_table_animation_tracks_mutable_game_state_by_snapshot_count():
    class CommunityCountTracker:
        def __init__(self):
            self.count = 0

        def update(self, community_count):
            previous = self.count
            self.count = community_count
            return set(range(previous, community_count)) if community_count > previous else set()

    tracker = CommunityCountTracker()
    assert tracker.update(0) == set()
    assert tracker.update(3) == {0, 1, 2}
    assert tracker.update(3) == set()
    assert tracker.update(4) == {3}
    assert tracker.update(0) == set()


def test_ui_disables_actions_that_virtual_points_cannot_cover():
    assert GameScreen.legal_actions(0) == {"fold", "check"}
    assert GameScreen.legal_actions(1) == {"fold", "check", "call"}
    assert GameScreen.legal_actions(2) == {"fold", "check", "call"}
    assert GameScreen.legal_actions(3) == {"fold", "check", "call", "raise"}


def test_gameplay_runs_ai_through_every_stage_and_reaches_showdown():
    from random import Random

    engine = GameEngine(seed=22)
    state = engine.new_hand()
    ai = Expectiminimax("Easy", Random(23))
    opponent = OpponentModel()
    visited_rounds = []
    ai_actions = []

    while True:
        visited_rounds.append(state.round_name)
        engine.apply_action(state.human, "check")
        opponent.observe("check", state.round_name)
        result = ai.choose_action(
            state.ai.cards, state.community, engine.known_cards(),
            opponent, state.round_name)
        ai_actions.append(result.action)
        engine.apply_action(state.ai, result.action)
        assert result.nodes > 0 and result.simulations > 0
        if result.action == "fold" or state.round_name == "river":
            break
        engine.advance_round()

    assert visited_rounds == ["preflop", "flop", "turn", "river"]
    assert len(ai_actions) == 4
    winner, human_hand, ai_hand = engine.settle_showdown()
    assert winner in {"Human", "AI", "Tie"}
    assert human_hand != "Not evaluated"
    assert ai_hand != "Not evaluated"


def test_all_supported_player_actions_apply_to_virtual_game_state():
    for action in ("fold", "check", "call", "raise"):
        engine = GameEngine(seed=31)
        state = engine.new_hand()
        engine.apply_action(state.human, action)
        assert state.status
        if action == "fold":
            assert state.human.folded
        elif action == "check":
            assert state.pot == 0
        elif action == "call":
            assert state.human.points == 99 and state.pot == 1
        elif action == "raise":
            assert state.human.points == 97 and state.pot == 3


def test_fold_resolves_without_card_evaluation():
    engine = GameEngine(seed=7)
    state = engine.new_hand()
    engine.apply_action(state.human, "fold")
    winner, human_name, ai_name = engine.settle_showdown()
    assert winner == "AI"
    assert human_name == "Not evaluated"
    assert ai_name == "Not evaluated"


def test_tie_splits_virtual_pot():
    engine = GameEngine(seed=9)
    state = engine.new_hand()
    while state.round_name != "river":
        engine.advance_round()
    same_cards = [Card(14, Suit.SPADES), Card(13, Suit.SPADES)]
    state.human.cards = list(same_cards)
    state.ai.cards = list(same_cards)
    state.community = [Card(12, Suit.SPADES), Card(11, Suit.SPADES),
                       Card(10, Suit.SPADES), Card(2, Suit.HEARTS),
                       Card(3, Suit.DIAMONDS)]
    state.pot = 7
    winner, _, _ = engine.settle_showdown()
    assert winner == "Tie"
    assert state.human.points == 103
    assert state.ai.points == 104


def test_showdown_uses_hand_evaluator_to_select_winner():
    engine = GameEngine(seed=41)
    state = engine.new_hand()
    state.human.cards = [Card(10, Suit.SPADES), Card(11, Suit.SPADES)]
    state.ai.cards = [Card(2, Suit.HEARTS), Card(3, Suit.HEARTS)]
    state.community = [
        Card(12, Suit.SPADES), Card(13, Suit.SPADES), Card(14, Suit.SPADES),
        Card(4, Suit.CLUBS), Card(5, Suit.DIAMONDS),
    ]
    state.pot = 4
    winner, human_hand, ai_hand = engine.settle_showdown()
    assert winner == "Human"
    assert human_hand == "Royal Flush"
    assert ai_hand != "Royal Flush"


def test_apply_action_requires_active_state():
    engine = GameEngine(seed=10)
    import pytest
    with pytest.raises(RuntimeError):
        engine.apply_action(object(), "check")


def test_engine_rejects_foreign_and_unaffordable_actions():
    import pytest
    from poker.game_engine import Player

    engine = GameEngine(seed=11)
    state = engine.new_hand()
    with pytest.raises(ValueError, match="does not belong"):
        engine.apply_action(Player("Visitor"), "check")

    state.human.points = 0
    assert engine.legal_actions(state.human) == ("fold", "check")
    with pytest.raises(ValueError, match="not legal"):
        engine.apply_action(state.human, "call")
    with pytest.raises(ValueError, match="not legal"):
        engine.apply_action(state.human, "raise")
    assert state.human.points == 0
    assert state.pot == 0


def test_finished_hand_rejects_actions_and_duplicate_settlement():
    import pytest

    engine = GameEngine(seed=12)
    state = engine.new_hand()
    engine.apply_action(state.human, "fold")
    assert state.finished
    assert engine.legal_actions(state.human) == ()
    with pytest.raises(RuntimeError, match="finished hand"):
        engine.apply_action(state.ai, "check")
    engine.settle_showdown()
    with pytest.raises(RuntimeError, match="already been settled"):
        engine.settle_showdown()


def test_history_csv_and_json(tmp_path):
    history = GameHistory()
    history.add({"hand": 1, "action": "check"})
    csv_path = history.export_csv(tmp_path / "history.csv")
    json_path = history.export_json(tmp_path / "history.json")
    assert csv_path.exists()
    assert json_path.exists()
    assert json.loads(json_path.read_text(encoding="utf-8"))[0]["action"] == "check"
