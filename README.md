# Educational Poker AI — Expectiminimax Simulator

A beginner-friendly Python/Tkinter Texas Hold'em-style card simulator for CSE440. The project uses only virtual points, has no betting service or real-money functionality, and demonstrates the three Expectiminimax node types with probability-based unknown-card outcomes.

## Features

- Standard 52-card deck and complete 5--7-card poker hand evaluation
- All 10 hand ranks, tie-break kickers, and Ace-low straights
- Genuine MAX, MIN, and CHANCE Expectiminimax nodes
- Easy, Medium, and Hard search settings
- Observable-action opponent model using public fold/check/call/raise history
- Premium dark Tkinter interface with a layered oval table, illustrated cards, player indicators, and animated card dealing
- Dedicated right-side AI decision panel plus analysis navigation with a live MAX/MIN/CHANCE trace and measured decision tree
- Statistics, game history, and beginner-friendly Expectiminimax help screens
- Explicit turn/status display, point-aware action availability, action tooltips, and confirmation before abandoning an unfinished hand
- Engine-enforced action legality, including player ownership, point affordability, and finished-hand protection
- Native Canvas charts for utility, decision time, difficulty, and outcomes; no visualization package required
- Background-thread AI search so the GUI stays responsive
- CSV and JSON game-history export
- AI timing, nodes, depth, simulation, and win statistics
- pytest unit tests

## Run

```powershell
cd C:\poker_game
python -m pip install pytest
python main.py
```

No third-party runtime library is required for the GUI: Python Tkinter is normally included with Python on Windows.

## Test

```powershell
python -m pytest -q
```

## How to Play

1. Select a difficulty.
2. Start a new hand.
3. Pay the $10 small blind, then call the $10 difference or raise; after the AI
   matches, later streets begin with Check available.
4. The AI searches in a background thread and selects the action with the highest modeled expected utility.
5. The table progresses from preflop through flop, turn, and river.
6. Export the collected history with CSV or JSON.

Each player starts with 1,000 virtual chips. The human posts a $10 small blind
and the AI posts a $20 big blind. Call is shown with the exact amount owed;
raises add at least $20 above the current bet. Stacks persist between hands,
and starting a new hand before settling refunds the unfinished hand's
contributions. The engine rejects actions that are unaffordable, out of turn,
or inconsistent with the current bet.

## Project Layout

- `poker/cards.py` — suits, ranks, cards, and deck
- `poker/hand_evaluator.py` — poker ranking and tie breakers
- `poker/expectiminimax.py` — action evaluation and search
- `poker/opponent_model.py` — public opponent-action behavior
- `poker/game_engine.py` — cards, rounds, points, and showdown
- `poker/gui.py` — application shell, navigation, and game/search coordination
- `poker/ui/theme.py` — shared dark palette and ttk styles
- `poker/ui/components.py` — reusable panels, cards, tooltips, and text views
- `poker/ui/screens.py` — game table, AI analysis, charts, history, and help screens
- `poker/history.py` — CSV/JSON export
- `poker/statistics.py` — AI performance metrics
- `tests/` — pytest coverage
- `docs/PROJECT_REPORT.md` — complete academic report

## Educational Notes

The AI does not treat private cards as known to the opponent. Unknown future community cards are sampled from the remaining 52-card deck at CHANCE nodes. The opponent model is updated only from visible human actions. Virtual points are not money and cannot be deposited, converted, or withdrawn.
