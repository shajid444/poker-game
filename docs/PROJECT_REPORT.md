# CSE440 Project Report: Educational Poker Game Simulator

## 1. Problem Statement

The project creates a simplified Texas Hold'em-style educational simulator in Python. A human player and AI alternate public actions across preflop, flop, turn, and river. The AI uses an Expectiminimax search and explains why it selected an action. No real-money wagering or gambling integration is included.

## 2. Objectives

- Demonstrate card representation and deterministic poker ranking.
- Explain MAX, MIN, and CHANCE search concepts interactively.
- Compare Easy, Medium, and Hard search resources.
- Build a small opponent model exclusively from observable actions.
- Preserve GUI responsiveness and exportable session history.
- Measure search time and resource use.

## 3. Deck and Hand Evaluation

A `Card` is an immutable `(rank, suit)` pair. `Deck` creates all 13 ranks for each of four suits, for 52 unique cards. Seven available cards (two hole cards and five community cards) are evaluated with every five-card combination. The lexicographic score tuple determines category and tie-breakers:

1. High card
2. One pair
3. Two pair
4. Three of a kind
5. Straight
6. Flush
7. Full house
8. Four of a kind
9. Straight flush
10. Royal flush

Ace-low `[A,2,3,4,5]` is normalized to a straight high-card rank of 5.

## 4. Expectiminimax

Expectiminimax differs from ordinary minimax because it contains chance nodes. The implementation models:

- **MAX:** evaluates the AI's legal public actions and selects the highest expected utility.
- **MIN:** represents unfavorable opponent behavior and lowers the utility of unfavorable public actions.
- **CHANCE:** samples unseen cards uniformly and averages hand-strength outcomes.

For a legal action `a`, the AI combines card-strength evaluation with a small risk term based on observed raises. CHANCE outcomes sample from cards not used by the known public/hole-card state. Deeper Easy/Medium/Hard searches use larger depth and sample counts.

### Difficulty Levels

| Level | Search depth | CHANCE samples |
|---|---:|---:|
| Easy | 2 | 8 |
| Medium | 3 | 18 |
| Hard | 4 | 30 |

## 5. Opponent Behavior Model

The opponent model stores only public action counts: fold, check, call, and raise. It never reads private cards. Laplace smoothing produces stable probabilities even after one observation:

`P(action) = (count(action) + 1) / (sum(counts) + number_of_actions)`

This model is imperfect, transparent, and deliberately observable-only.

## 6. GUI Architecture

The interface uses a shared dark visual system and reusable Tkinter components for panels, metrics, card faces, tooltips, and scrollable logs. Navigation separates Home, Play Game, AI Analysis, Statistics, Game History, and About Project views. The play view uses a layered oval canvas table with virtual-point indicators, concealed AI cards until showdown, a stage indicator, and an adjacent live decision dashboard.

AI search runs on a worker thread. Search events are passed through a thread-safe queue and rendered by the Tkinter event loop. The decision tree displays action utilities and node counts returned from the algorithm's trace. Statistics charts are drawn with native Tk Canvas because Matplotlib is not a project dependency; charts remain empty until real decisions and outcomes are recorded.

## 7. Virtual Points and Fairness

The simulator has no deposits, stakes, cash conversion, or external gambling connections. Chips are arbitrary session numbers used for a lesson-only showdown; they have no real-world value. Each hand posts a $10/$20 blind, tracks the amount each player has committed on the current street, and only offers call when chips are owed. A matched bet returns the player to check/raise options on the next street. The engine is authoritative about player ownership, turn order, affordability, and hand completion, so direct calls cannot spend more chips than the player has or settle a hand twice.

## 8. History and Evaluation

Each human and AI action can be persisted to CSV or JSON. Records include hand number, round, actor, action, pot, points, utility, time, nodes, and search depth. Session metrics report average decision time, node count, depth, simulated outcomes, and win counts.

## 9. Testing

The pytest suite covers the 52-card deck, dealing, each major hand category, Ace-low straights, royal flush, tie breakers, round progression, action probabilities, difficulty settings, engine-enforced action legality, completed-hand protection, AI action filtering, and history export.

## 10. Limitations

This is a teaching approximation, not a professional poker solver. It uses simplified heads-up betting rounds and a hand-strength heuristic; side pots and full combinatorial showdown probabilities are outside the scope of CSE440. These limitations should be communicated when interpreting AI decisions.

## 11. Conclusion

The project demonstrates an integrated AI search application: card generation, full deterministic hand ranking, adversarial and chance reasoning, a transparent behavior model, GUI threading, session export, and unit-tested modules.
