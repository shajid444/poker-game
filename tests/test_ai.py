from random import Random

from poker.cards import Deck
from poker.expectiminimax import Expectiminimax
from poker.opponent_model import OpponentModel


def test_ai_returns_utility_and_valid_action():
    deck = Deck(Random(1))
    cards = deck.deal(2)
    community = deck.deal(3)
    result = Expectiminimax("Easy", Random(2)).choose_action(
        cards, community, cards + community, OpponentModel(), "flop"
    )
    assert result.action in {"fold", "check", "call", "raise"}
    assert result.nodes > 0
    assert result.decision_time_ms >= 0


def test_difficulty_settings_increase_search_depth():
    ai_easy = Expectiminimax("Easy", Random(1))
    ai_hard = Expectiminimax("Hard", Random(1))
    assert ai_easy.max_depth < ai_hard.max_depth
    assert ai_easy.chance_samples < ai_hard.chance_samples


def test_ai_search_only_returns_affordable_actions():
    deck = Deck(Random(30))
    cards = deck.deal(2)
    community = deck.deal(3)
    result = Expectiminimax("Easy", Random(31)).choose_action(
        cards, community, cards + community, OpponentModel(), "flop",
        available_actions=("fold", "check"),
    )
    assert result.action in {"fold", "check"}
    assert set(result.action_utilities) == {"fold", "check"}
    assert result.node_counts["MAX"] == 2


def test_search_records_max_chance_and_min_node_types():
    ai = Expectiminimax("Easy", Random(3))
    original_search = ai._search
    visited = []

    def recording_search(node_type, ai_cards, community, known_used_cards,
                         opponent, round_name, prior_action, depth):
        visited.append(node_type)
        return original_search(node_type, ai_cards, community, known_used_cards,
                               opponent, round_name, prior_action, depth)

    ai._search = recording_search
    deck = Deck(Random(4))
    cards = deck.deal(2)
    community = deck.deal(3)
    ai.choose_action(cards, community, cards + community,
                     OpponentModel(), "flop")

    assert "MAX" in visited
    assert "CHANCE" in visited
    assert "MIN" in visited


def test_search_result_metrics_and_live_events_come_from_search():
    ai = Expectiminimax("Easy", Random(14))
    deck = Deck(Random(15))
    cards = deck.deal(2)
    community = deck.deal(5)
    events = []
    result = ai.choose_action(
        cards, community, cards + community, OpponentModel(), "river",
        event_callback=events.append,
    )

    assert result.action_utilities[result.action] == result.utility
    assert set(result.action_utilities) == {"fold", "check", "call", "raise"}
    assert sum(result.node_counts.values()) == result.nodes
    assert result.node_counts["MAX"] == 4
    assert result.node_counts["MIN"] > 0
    assert result.node_counts["CHANCE"] >= result.simulations
    chance_utilities = {
        str(event["action"]): float(event["utility"])
        for event in result.trace
        if event.get("kind") == "utility" and event.get("node_type") == "CHANCE"
    }
    assert chance_utilities == result.action_utilities
    assert events == result.trace
    assert any(event.get("kind") == "decision" for event in events)


def test_observed_actions_create_smoothed_distribution():
    model = OpponentModel()
    model.observe("raise", "flop")
    model.observe("raise", "flop")
    model.observe("fold", "flop")
    dist = model.predicted_distribution()
    assert dist["raise"] > dist["fold"]
    assert abs(sum(dist.values()) - 1.0) < 1e-9
