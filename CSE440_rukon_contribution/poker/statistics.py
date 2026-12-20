"""AI performance and session statistics."""

from dataclasses import dataclass, field


@dataclass
class PerformanceStats:
    decisions: int = 0
    total_decision_ms: float = 0.0
    total_nodes: int = 0
    depths: list[int] = field(default_factory=list)
    simulation_count: int = 0
    human_wins: int = 0
    ai_wins: int = 0
    ties: int = 0
    decision_history: list[dict[str, float | str]] = field(default_factory=list)
    outcome_history: list[str] = field(default_factory=list)

    def record_decision(self, decision_time_ms: float, nodes: int, depth: int,
                        simulations: int, difficulty: str = "Medium",
                        action: str = "unknown",
                        utility: float | None = None) -> None:
        self.decisions += 1
        self.total_decision_ms += decision_time_ms
        self.total_nodes += nodes
        self.depths.append(depth)
        self.simulation_count += simulations
        record: dict[str, float | str] = {
            "decision": self.decisions,
            "time_ms": decision_time_ms,
            "nodes": nodes,
            "depth": depth,
            "simulations": simulations,
            "difficulty": difficulty,
            "action": action,
        }
        if utility is not None:
            record["utility"] = utility
        self.decision_history.append(record)

    def record_result(self, winner: str) -> None:
        self.outcome_history.append(winner)
        if winner == "Human":
            self.human_wins += 1
        elif winner == "AI":
            self.ai_wins += 1
        else:
            self.ties += 1

    def summary(self) -> dict[str, int | float]:
        average_ms = self.total_decision_ms / self.decisions if self.decisions else 0.0
        average_depth = sum(self.depths) / len(self.depths) if self.depths else 0.0
        games_played = len(self.outcome_history)
        return {
            "decisions": self.decisions,
            "games_played": games_played,
            "average_decision_ms": round(average_ms, 2),
            "total_nodes": self.total_nodes,
            "average_depth": round(average_depth, 2),
            "simulation_results": self.simulation_count,
            "human_wins": self.human_wins,
            "ai_wins": self.ai_wins,
            "ties": self.ties,
            "ai_win_percentage": round(
                self.ai_wins / games_played * 100, 1
            ) if games_played else 0.0,
        }
