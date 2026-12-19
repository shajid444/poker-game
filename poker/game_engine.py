"""Core educational Texas Hold'em-style game loop."""

from dataclasses import dataclass, field
from random import Random

from .cards import Card, Deck
from .hand_evaluator import evaluate_cards


@dataclass
class Player:
    name: str
    cards: list[Card] = field(default_factory=list)
    points: int = 1000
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
    human_bet: int = 0
    ai_bet: int = 0
    human_contributed: int = 0
    ai_contributed: int = 0
    next_actor: str | None = "human"
    pending_players: set[str] = field(default_factory=set)

    def bet_for(self, player: Player) -> int:
        if player is self.human:
            return self.human_bet
        if player is self.ai:
            return self.ai_bet
        raise ValueError("Player does not belong to the active hand")

    def amount_to_call(self, player: Player) -> int:
        return max(0, max(self.human_bet, self.ai_bet) - self.bet_for(player))


class GameEngine:
    ROUNDS = ("preflop", "flop", "turn", "river")
    STARTING_STACK = 1000
    SMALL_BLIND = 10
    BIG_BLIND = 20
    MIN_RAISE = 20

    def __init__(self, seed: int | None = None) -> None:
        self.random = Random(seed)
        self.state: GameState | None = None
        self._human_points = self.STARTING_STACK
        self._ai_points = self.STARTING_STACK

    def new_hand(self) -> GameState:
        if self.state is not None and not self.state.settled:
            self._human_points = self.state.human.points + self.state.human_contributed
            self._ai_points = self.state.ai.points + self.state.ai_contributed

        deck = Deck(self.random)
        deck.shuffle()
        human = Player("Human", points=self._human_points)
        ai = Player("AI", points=self._ai_points)
        human.cards = deck.deal(2)
        ai.cards = deck.deal(2)
        hand_number = 1 if self.state is None else self.state.hand_number + 1
        state = GameState(
            human, ai, [], deck, 0, "preflop", hand_number,
            "Preflop: choose an action",
        )
        self.state = state
        self._contribute(state, human, min(self.SMALL_BLIND, human.points))
        self._contribute(state, ai, min(self.BIG_BLIND, ai.points))
        state.pending_players = {"human", "ai"}
        state.next_actor = "human"
        state.status = f"Your turn (preflop). You owe ${state.amount_to_call(human)} to stay in."
        return state

    def advance_round(self) -> str:
        state = self.state
        if state is None:
            raise RuntimeError("Start a hand before advancing")
        if state.finished:
            raise RuntimeError("Cannot advance a finished hand")
        if state.pending_players:
            raise RuntimeError("Finish the current betting round before advancing")
        index = self.ROUNDS.index(state.round_name)
        if index >= len(self.ROUNDS) - 1:
            return state.round_name
        if state.round_name == "preflop":
            state.community.extend(state.deck.deal(3))
            state.round_name = "flop"
        elif state.round_name == "flop":
            state.community.extend(state.deck.deal(1))
            state.round_name = "turn"
        elif state.round_name == "turn":
            state.community.extend(state.deck.deal(1))
            state.round_name = "river"
        state.human_bet = 0
        state.ai_bet = 0
        state.pending_players = {"human", "ai"}
        state.next_actor = "human"
        state.status = f"{state.round_name.title()}: no bet. Check or raise."
        return state.round_name

    def legal_actions(self, player: Player) -> tuple[str, ...]:
        """Return affordable actions for the player whose turn it is."""
        state = self.state
        if state is None:
            raise RuntimeError("Start a hand before requesting legal actions")
        if player is not state.human and player is not state.ai:
            raise ValueError("Player does not belong to the active hand")
        if state.finished or player.folded:
            return ()
        actor = "human" if player is state.human else "ai"
        if actor != state.next_actor:
            return ()

        owed = state.amount_to_call(player)
        actions = ["fold"]
        if owed == 0:
            actions.append("check")
        elif player.points >= owed:
            actions.append("call")
        if player.points >= owed + self.MIN_RAISE:
            actions.append("raise")
        return tuple(actions)

    def apply_action(self, player: Player, action: str,
                     raise_amount: int = MIN_RAISE) -> None:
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
            raise ValueError(f"{action.title()} is not legal at this point in the hand")

        actor = "human" if player is state.human else "ai"
        opponent = "ai" if actor == "human" else "human"
        owed = state.amount_to_call(player)
        if action == "fold":
            player.folded = True
            state.finished = True
            state.pending_players.clear()
            state.next_actor = None
            state.status = f"{player.name} folded."
            return

        if action == "check":
            state.pending_players.discard(actor)
            state.status = f"{player.name} checked."
        elif action == "call":
            self._contribute(state, player, owed)
            state.pending_players.discard(actor)
            state.status = f"{player.name} called ${owed}."
        else:
            if not isinstance(raise_amount, int) or raise_amount < self.MIN_RAISE:
                raise ValueError(
                    f"Raise must be at least ${self.MIN_RAISE} above the current bet"
                )
            cost = owed + raise_amount
            if cost > player.points:
                raise ValueError(f"Raise costs ${cost}, but only ${player.points} remain")
            self._contribute(state, player, cost)
            state.pending_players = {opponent}
            state.status = f"{player.name} raised ${raise_amount}."

        if state.pending_players:
            state.next_actor = "human" if "human" in state.pending_players else "ai"
        else:
            state.next_actor = None

    def _contribute(self, state: GameState, player: Player, amount: int) -> None:
        player.points -= amount
        state.pot += amount
        if player is state.human:
            state.human_bet += amount
            state.human_contributed += amount
        else:
            state.ai_bet += amount
            state.ai_contributed += amount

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
        self._human_points = state.human.points
        self._ai_points = state.ai.points
        state.status = detail
        state.finished = True
        state.settled = True
        state.next_actor = None
        state.pending_players.clear()
        return winner, human_name, ai_name
