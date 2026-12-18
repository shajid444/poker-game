"""Core educational Texas Hold'em-style game loop."""

from dataclasses import dataclass, field
from random import Random

from .cards import Card, Deck
from .hand_evaluator import evaluate_cards


@dataclass
class Player:
    name: str
    cards: list[Card] = field(default_factory=list)
    points: int = 100
    folded: bool = False


@dataclass
class GameState:
    human: Player
    ai: Player
    community: list[Card] = field(default_factory=list)
    deck: Deck = field(default_factory=Deck)
    pot: int = 0
    round_name: str = "preflop"
    hand_number: int = 1
    status: str = "Choose an action"
    finished: bool = False
    settled: bool = False


class GameEngine:
    ROUNDS = ("preflop", "flop", "turn", "river")

    def __init__(self, seed: int | None = None) -> None:
        self.random = Random(seed)
        self.state: GameState | None = None

    def new_hand(self) -> GameState:
        deck = Deck(self.random)
        deck.shuffle()
        human = Player("Human")
        ai = Player("AI")
        human.cards = deck.deal(2)
        ai.cards = deck.deal(2)
        hand_number = 1 if self.state is None else self.state.hand_number + 1
        self.state = GameState(human, ai, [], deck, 0, "preflop", hand_number,
                               "Preflop: choose an action")
        return self.state

    def advance_round(self) -> str:
        if self.state is None:
            raise RuntimeError("Start a hand before advancing")
        if self.state.finished:
            raise RuntimeError("Cannot advance a finished hand")
        index = self.ROUNDS.index(self.state.round_name)
        if index >= len(self.ROUNDS) - 1:
            return self.state.round_name
        if self.state.round_name == "preflop":
            self.state.community.extend(self.state.deck.deal(3))
            self.state.round_name = "flop"
        elif self.state.round_name == "flop":
            self.state.community.extend(self.state.deck.deal(1))
            self.state.round_name = "turn"
        elif self.state.round_name == "turn":
            self.state.community.extend(self.state.deck.deal(1))
            self.state.round_name = "river"
        self.state.status = f"{self.state.round_name.title()}: choose an action"
        return self.state.round_name

    def legal_actions(self, player: Player) -> tuple[str, ...]:
        """Return actions the player can afford in the current active hand."""
        state = self.state
        if state is None:
            raise RuntimeError("Start a hand before requesting legal actions")
        if player is not state.human and player is not state.ai:
            raise ValueError("Player does not belong to the active hand")
        if state.finished or player.folded:
            return ()

        actions = ["fold", "check"]
        if player.points >= 1:
            actions.append("call")
        if player.points >= 3:
            actions.append("raise")
        return tuple(actions)

    def apply_action(self, player: Player, action: str, raise_amount: int = 3) -> None:
        state = self.state
        if state is None:
            raise RuntimeError("Start a hand before applying actions")
        if not isinstance(action, str) or action not in {
            "fold", "check", "call", "raise"
        }:
            raise ValueError(f"Unknown action: {action}")
        if state.finished:
            raise RuntimeError("Cannot apply an action to a finished hand")
        if action not in self.legal_actions(player):
            raise ValueError(
                f"{action.title()} is not legal with {player.points} virtual points"
            )
        if action == "fold":
            player.folded = True
            state.finished = True
            state.status = f"{player.name} folded."
        elif action in {"call", "raise"}:
            if action == "raise":
                if not isinstance(raise_amount, int) or raise_amount < 3:
                    raise ValueError("Raise must cost at least 3 virtual points")
                if raise_amount > player.points:
                    raise ValueError(
                        f"Raise is not affordable with {player.points} virtual points"
                    )
                cost = raise_amount
            else:
                cost = 1
            player.points -= cost
            state.pot += cost
            state.status = f"{player.name} chose {action}."
        else:
            state.status = f"{player.name} checked."

    def known_cards(self) -> list[Card]:
        """Return cards known to the AI: its hole cards and the board."""
        if self.state is None:
            return []
        return self.state.ai.cards + self.state.community

    def settle_showdown(self) -> tuple[str, str, str]:
        state = self.state
        if state is None:
            raise RuntimeError("No active game")
        if state.settled:
            raise RuntimeError("This hand has already been settled")

        if state.human.folded:
            winner, detail = "AI", "Human folded"
            human_name, ai_name = "Not evaluated", "Not evaluated"
        elif state.ai.folded:
            winner, detail = "Human", "AI folded"
            human_name, ai_name = "Not evaluated", "Not evaluated"
        else:
            human_cards = state.human.cards + state.community
            ai_cards = state.ai.cards + state.community
            if len(human_cards) < 5 or len(ai_cards) < 5:
                raise ValueError("Showdown requires at least five cards per player")
            human_score, human_name = evaluate_cards(human_cards)
            ai_score, ai_name = evaluate_cards(ai_cards)
            if human_score > ai_score:
                winner, detail = "Human", f"Human wins with {human_name}"
            elif ai_score > human_score:
                winner, detail = "AI", f"AI wins with {ai_name}"
            else:
                winner, detail = "Tie", f"Both have {human_name}"

        if winner == "Human":
            state.human.points += state.pot
        elif winner == "AI":
            state.ai.points += state.pot
        elif winner == "Tie":
            human_share = state.pot // 2
            state.human.points += human_share
            state.ai.points += state.pot - human_share
        state.status = detail
        state.finished = True
        state.settled = True
        return winner, human_name, ai_name
