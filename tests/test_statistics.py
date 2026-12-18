from poker.statistics import PerformanceStats


def test_statistics_keep_observed_decisions_and_completed_games():
    stats = PerformanceStats()
    stats.record_decision(12.5, 20, 2, 8, difficulty="Easy",
                          action="call", utility=0.73)
    stats.record_decision(18.5, 36, 3, 18, difficulty="Medium",
                          action="raise", utility=0.81)
    stats.record_result("AI")
    stats.record_result("Human")
    stats.record_result("Tie")

    summary = stats.summary()
    assert summary["games_played"] == 3
    assert summary["ai_wins"] == 1
    assert summary["human_wins"] == 1
    assert summary["ties"] == 1
    assert summary["ai_win_percentage"] == 33.3
    assert stats.decision_history[0]["difficulty"] == "Easy"
    assert stats.decision_history[1]["utility"] == 0.81
