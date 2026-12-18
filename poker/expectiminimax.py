"""Genuine Expectiminimax search for the educational poker simulator.

MAX chooses the human/AI player's best action, MIN represents an informed
adversary, and CHANCE averages possible unknown-card outcomes by probability.
"""

from dataclasses import dataclass, field
from random import Random
import time
from typing import Callable, Sequence

from .cards import Card, Deck
from .hand_evaluator import evaluate_cards
from .opponent_model import OpponentModel


DIFFICULTIES = {
    "Easy": {"depth": 2, "chance_samples": 8},
    "Medium": {"depth": 3, "chance_samples": 18},
    "Hard": {"depth": 4, "chance_samples": 30},
}


@dataclass
class SearchResult:
    action: str
    utility: float
    decision_time_ms: float
    nodes: int
    depth: int
    explanation: str
    simulations: int = 0
    action_utilities: dict[str, float] = field(default_factory=dict)
    node_counts: dict[str, int] = field(default_factory=dict)
    trace: list[dict[str, object]] = field(default_factory=list)


class Expectiminimax:
    def __init__(self, difficulty: str = "Medium", random: Random | None = None) -> None:
        if difficulty not in DIFFICULTIES:
            raise ValueError(f"Unknown difficulty: {difficulty}")
        settings = DIFFICULTIES[difficulty]
        self.difficulty = difficulty
        self.max_depth = settings["depth"]
        self.chance_samples = settings["chance_samples"]
        self.random = random or Random()

    def choose_action(self, ai_cards: list[Card], community: list[Card],
                      known_used_cards: list[Card], opponent: OpponentModel,
                      round_name: str,
                      event_callback: Callable[[dict[str, object]], None] | None = None,
                      available_actions: Sequence[str] | None = None,
                      ) -> SearchResult:
        """Choose the action at the root MAX node using expected utility."""
        actions = tuple(available_actions) if available_actions is not None else (
            "fold", "check", "call", "raise")
        if not actions or len(set(actions)) != len(actions) or any(
            action not in {"fold", "check", "call", "raise"} for action in actions
        ):
            raise ValueError("available_actions must contain unique legal action names")
        start = time.perf_counter()
        self.nodes = 0
        self.simulations = 0
        self.node_counts = {"MAX": 0, "MIN": 0, "CHANCE": 0}
        self.trace: list[dict[str, object]] = []
        self.event_callback = event_callback
        self._emit("status", message="Evaluating available actions.")

        values = {
            action: self._search("MAX", ai_cards, community, known_used_cards,
                                 opponent, round_name, action, self.max_depth)
            for action in actions
        }
        for action, utility in values.items():
            self._emit("action", node_type="MAX", action=action, utility=utility,
                       message=f"Expected utility for {action}: {utility:.3f}")
        best_action = max(values, key=lambda action: (values[action], action != "fold"))
        elapsed = (time.perf_counter() - start) * 1000

        self._emit("decision", node_type="MAX", action=best_action,
                   utility=values[best_action],
                   message=f"Selected {best_action.upper()} with utility "
                           f"{values[best_action]:.3f}.")
        opponent_note = opponent.explain()
        explanation = (
            f"{round_name.title()} decision: {best_action.upper()} has the highest "
            f"expected utility ({values[best_action]:.3f}). MAX compares the available "
            f"actions, CHANCE averages sampled unseen-card outcomes, and MIN models "
            f"the adverse response. "
            f"{opponent_note}"
        )
        return SearchResult(best_action, values[best_action], elapsed, self.nodes,
                            self.max_depth, explanation, self.simulations, values.copy(),
                            self.node_counts.copy(), list(self.trace))

    def _emit(self, kind: str, **details: object) -> None:
        event: dict[str, object] = {"kind": kind, **details}
        self.trace.append(event)
        if self.event_callback is not None:
            self.event_callback(event)

    def _search(self, node_type: str, ai_cards: list[Card], community: list[Card],
                known_used_cards: list[Card], opponent: OpponentModel,
                round_name: str, prior_action: str | None, depth: int) -> float:
        """Recursively process a MAX, CHANCE, or MIN Expectiminimax node."""
        self.nodes += 1
        self.node_counts[node_type] += 1
        self._emit("node", node_type=node_type, depth=depth, action=prior_action)
        if depth <= 0:
            utility = self._terminal_utility(ai_cards, community)
            self._emit("utility", node_type=node_type, utility=utility,
                       message=f"Terminal utility: {utility:.3f}")
            return utility

        if node_type == "MAX":
            if prior_action in ("fold", "check", "call", "raise"):
                return self._search("CHANCE", ai_cards, community, known_used_cards,
                                    opponent, round_name, prior_action, depth - 1)
            action_values = {
                action: self._search("CHANCE", ai_cards, community, known_used_cards,
                                     opponent, round_name, action, depth - 1)
                for action in ("fold", "check", "call", "raise")
            }
            return max(action_values.values())

        if node_type == "CHANCE":
            utility = self._chance_node(ai_cards, community, known_used_cards, opponent,
                                        round_name, prior_action or "check", depth)
            self._emit("utility", node_type="CHANCE", action=prior_action,
                       utility=utility,
                       message=f"Expected utility after chance outcomes: {utility:.3f}")
            return utility

        if node_type == "MIN":
            opponent_values = {
                action: self._opponent_action_utility(
                    action, ai_cards, community, prior_action or "check", opponent
                )
                for action in ("fold", "check", "call", "raise")
            }
            utility = min(opponent_values.values())
            self._emit("utility", node_type="MIN", action=prior_action,
                       utility=utility,
                       message=f"MIN selected the least favorable response: {utility:.3f}")
            return utility

        raise ValueError(f"Unknown Expectiminimax node type: {node_type}")

    def _chance_node(self, ai_cards: list[Card], community: list[Card],
                     known_used_cards: list[Card], opponent: OpponentModel,
                     round_name: str, ai_action: str, depth: int) -> float:
        """CHANCE node: uniformly sample unknown cards and weight outcomes."""
        used = set(known_used_cards)
        unseen = [card for card in Deck().cards if card not in used]
        unknown_needed = max(0, 5 - len(community))

        if unknown_needed == 0 or not unseen:
            strength = self._hand_strength(ai_cards, community)
            immediate = self._ai_action_utility(ai_action, strength)
            adversarial = self._search("MIN", ai_cards, community, known_used_cards,
                                       opponent, round_name, ai_action, depth)
            self.simulations += 1
            self.nodes += 1
            self.node_counts["CHANCE"] += 1
            self._emit("outcome", node_type="CHANCE", action=ai_action,
                       probability=1.0,
                       utility=0.65 * immediate + 0.35 * adversarial)
            return 0.65 * immediate + 0.35 * adversarial

        sample_count = min(self.chance_samples, len(unseen))
        weighted_total = 0.0
        for _ in range(sample_count):
            outcome = self.random.sample(unseen, min(unknown_needed, len(unseen)))
            sampled_community = list(community) + outcome
            strength = self._hand_strength(ai_cards, sampled_community)
            immediate = self._ai_action_utility(ai_action, strength)
            adversarial = self._search("MIN", ai_cards, sampled_community,
                                       known_used_cards, opponent, round_name,
                                       ai_action, depth)
            probability = 1.0 / sample_count
            outcome_utility = 0.65 * immediate + 0.35 * adversarial
            weighted_total += probability * outcome_utility
            self.simulations += 1
            self.nodes += 1
            self.node_counts["CHANCE"] += 1
            self._emit("outcome", node_type="CHANCE", action=ai_action,
                       probability=probability,
                       utility=outcome_utility,
                       message=f"Outcome {_ + 1}/{sample_count}: "
                               f"P={probability:.3f}, utility={outcome_utility:.3f}")

        return weighted_total

    def _terminal_utility(self, ai_cards: list[Card], community: list[Card]) -> float:
        return self._hand_strength(ai_cards, community)

    def _ai_action_utility(self, action: str, strength: float) -> float:
        base = {
            "fold": 0.05,
            "check": 0.35,
            "call": 0.20,
            "raise": 0.10,
        }[action]
        multiplier = {"fold": 0.0, "check": 0.65, "call": 0.80, "raise": 0.90}[action]
        return base + multiplier * strength

    def _hand_strength(self, ai_cards: list[Card], community: list[Card]) -> float:
        if len(ai_cards) + len(community) < 5:
            return 0.15
        score, _ = evaluate_cards(ai_cards + community)
        category = score[0]
        normalized = category / 9.0
        kicker = sum(score[1:]) / (105.0 * max(1, len(score) - 1))
        return max(0.0, min(1.0, normalized * 0.85 + kicker * 0.15))

    def _opponent_action_utility(self, action: str, ai_cards: list[Card],
                                 community: list[Card], ai_action: str,
                                 opponent: OpponentModel) -> float:
        strength = self._hand_strength(ai_cards, community)
        ai_value = self._ai_action_utility(ai_action, strength)
        penalties = {"fold": 0.18, "check": 0.03, "call": 0.08, "raise": 0.20}
        probability = opponent.predicted_distribution().get(action, 0.25)
        behavior_penalty = penalties[action] * probability
        if action == "fold":
            return ai_value + behavior_penalty
        return ai_value - behavior_penalty
