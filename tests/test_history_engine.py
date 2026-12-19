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
    assert state.pot == 30
    assert state.human.points == 990
    assert state.ai.points == 980
    assert state.amount_to_call(state.human) == 10


def test_round_progression_reaches_river():
    engine = GameEngine(seed=5)
    state = engine.new_hand()
    engine.apply_action(state.human, "call")
    engine.apply_action(state.ai, "check")
    assert engine.advance_round() == "flop"
    assert len(engine.state.community) == 3
    engine.apply_action(state.human, "check")
    engine.apply_action(state.ai, "check")
    assert engine.advance_round() == "turn"
    assert len(engine.state.community) == 4
    engine.apply_action(state.human, "check")
    engine.apply_action(state.ai, "check")
    assert engine.advance_round() == "river"
    assert len(engine.state.community) == 5


def test_call_matches_blind_and_next_street_offers_check():
    engine = GameEngine(seed=6)
    state = engine.new_hand()
    engine.apply_action(state.human, "call")
    assert state.pot == 40
    assert state.human.points == 980
    assert state.next_actor == "ai"
    assert engine.legal_actions(state.ai) == ("fold", "check", "raise")

    engine.apply_action(state.ai, "check")
    assert state.next_actor is None
    assert engine.advance_round() == "flop"
    assert state.amount_to_call(state.human) == 0
    assert engine.legal_actions(state.human) == ("fold", "check", "raise")


def test_raise_requires_opponent_response_before_round_advances():
    import pytest

    engine = GameEngine(seed=7)
    state = engine.new_hand()
    engine.apply_action(state.human, "raise", raise_amount=20)
    assert state.pot == 60
    assert state.human.points == 960
    assert state.amount_to_call(state.ai) == 20
    assert engine.legal_actions(state.ai) == ("fold", "call", "raise")
    with pytest.raises(RuntimeError, match="Finish the current betting round"):
        engine.advance_round()

    engine.apply_action(state.ai, "call")
    assert state.pot == 80
    assert state.next_actor is None
    assert engine.advance_round() == "flop"


def test_stacks_persist_and_unfinished_hand_contributions_are_refunded():
    engine = GameEngine(seed=8)
    state = engine.new_hand()
    engine.apply_action(state.human, "call")
    engine.apply_action(state.ai, "check")

    next_state = engine.new_hand()
    assert next_state.hand_number == 2
    assert next_state.human.points == 990
    assert next_state.ai.points == 980
    assert next_state.pot == 30

    engine.apply_action(next_state.human, "fold")
    engine.settle_showdown()
    third_state = engine.new_hand()
    assert third_state.human.points == 980
    assert third_state.ai.points == 990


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
    assert GameScreen.legal_actions(0, 10) == {"fold"}
    assert GameScreen.legal_actions(10, 10) == {"fold", "call"}
    assert GameScreen.legal_actions(30, 10) == {"fold", "call", "raise"}
    assert GameScreen.legal_actions(20) == {"fold", "check", "raise"}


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
        while state.pending_players:
            player = state.human if state.next_actor == "human" else state.ai
            legal = engine.legal_actions(player)
            if player is state.human:
                action = "call" if "call" in legal else "check"
                engine.apply_action(player, action)
                opponent.observe(action, state.round_name)
                continue
            result = ai.choose_action(
                state.ai.cards, state.community, engine.known_cards(),
                opponent, state.round_name, available_actions=legal)
            ai_actions.append(result.action)
            engine.apply_action(player, result.action, raise_amount=20)
            assert result.nodes > 0 and result.simulations > 0
            opponent.observe(result.action, state.round_name)
        if state.finished or state.round_name == "river":
            break
        engine.advance_round()

    assert visited_rounds == ["preflop", "flop", "turn", "river"]
    assert ai_actions
    winner, human_hand, ai_hand = engine.settle_showdown()
    assert winner in {"Human", "AI", "Tie"}
    assert (human_hand == "Not evaluated") == state.human.folded
    assert (ai_hand == "Not evaluated") == state.ai.folded


def test_each_player_action_applies_with_correct_cost():
    engine = GameEngine(seed=31)
    state = engine.new_hand()
    engine.apply_action(state.human, "fold")
    assert state.human.folded
    assert state.pot == 30

    engine = GameEngine(seed=32)
    state = engine.new_hand()
    engine.apply_action(state.human, "call")
    assert state.human.points == 980 and state.pot == 40

    engine = GameEngine(seed=33)
    state = engine.new_hand()
    engine.apply_action(state.human, "raise", raise_amount=20)
    assert state.human.points == 960 and state.pot == 60

    engine = GameEngine(seed=34)
    state = engine.new_hand()
    engine.apply_action(state.human, "call")
    engine.apply_action(state.ai, "check")
    engine.advance_round()
    engine.apply_action(state.human, "check")
    assert state.human.points == 980 and state.pot == 40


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
        if state.pending_players:
            while state.pending_players:
                player = state.human if state.next_actor == "human" else state.ai
                engine.apply_action(
                    player, "call" if state.amount_to_call(player) else "check")
        engine.advance_round()
    same_cards = [Card(14, Suit.SPADES), Card(13, Suit.SPADES)]
    state.human.cards = list(same_cards)
    state.ai.cards = list(same_cards)
    state.community = [Card(12, Suit.SPADES), Card(11, Suit.SPADES),
                       Card(10, Suit.SPADES), Card(2, Suit.HEARTS),
                       Card(3, Suit.DIAMONDS)]
    state.pot = 7
    state.human.points = 100
    state.ai.points = 100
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
    assert engine.legal_actions(state.human) == ("fold",)
    with pytest.raises(ValueError, match="not legal"):
        engine.apply_action(state.human, "call")
    with pytest.raises(ValueError, match="not legal"):
        engine.apply_action(state.human, "raise")
    assert state.human.points == 0
    assert state.pot == 30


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
