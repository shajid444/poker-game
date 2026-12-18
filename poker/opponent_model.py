"""Observable-action opponent behavior model.

No private cards or hidden player knowledge are used. The model learns only
from public folds, checks, calls, and raises.
"""


class OpponentModel:
    def __init__(self) -> None:
        self.action_counts = {"fold": 0, "check": 0, "call": 0, "raise": 0}
        self.round_counts = {"preflop": 0, "flop": 0, "turn": 0, "river": 0}

    def observe(self, action: str, round_name: str) -> None:
        action = action.lower()
        if action in self.action_counts:
            self.action_counts[action] += 1
        if round_name in self.round_counts:
            self.round_counts[round_name] += 1

    def predicted_distribution(self) -> dict[str, float]:
        counts = self.action_counts
        total = sum(counts.values())
        if total == 0:
            return {"fold": 0.20, "check": 0.30, "call": 0.35, "raise": 0.15}

        # Laplace smoothing keeps probabilities stable after one or two actions.
        smoothed = {name: count + 1 for name, count in counts.items()}
        denominator = sum(smoothed.values())
        return {name: value / denominator for name, value in smoothed.items()}

    def explain(self) -> str:
        total = sum(self.action_counts.values())
        if total == 0:
            return "Opponent model: no observations; using neutral prior behavior."
        best = max(self.action_counts, key=self.action_counts.get)
        return f"Opponent model: '{best}' is the most frequently observed public action ({self.action_counts[best]}/{total})."
