"""Premium, responsive Tkinter interface for the poker learning simulator."""

from __future__ import annotations

import logging
from queue import Empty, Queue
import threading
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

from .expectiminimax import Expectiminimax, SearchResult
from .game_engine import GameEngine
from .history import GameHistory
from .opponent_model import OpponentModel
from .statistics import PerformanceStats
from .ui.screens import (
    AboutScreen,
    AIAnalysisScreen,
    GameScreen,
    HistoryScreen,
    HowToPlayScreen,
    HomeScreen,
    StatisticsScreen,
)
from .ui.theme import COLORS, FONT, configure_styles


NAV_ITEMS = (
    ("Home", "⌂"),
    ("Play Game", "♠"),
    ("AI Analysis", "◈"),
    ("Statistics", "▥"),
    ("Game History", "≡"),
    ("About Project", "?"),
    ("How to Play", "i"),
)

logger = logging.getLogger(__name__)


class PokerApp(tk.Tk):
    """Application shell coordinating navigation, game state, and AI search."""

    def __init__(self) -> None:
        super().__init__()
        self.title("Poker AI Simulator - Expectiminimax")
        self.geometry("1280x720")
        self.minsize(980, 620)
        self.configure(bg=COLORS["background"])
        configure_styles(self)

        self.engine = GameEngine()
        self.history = GameHistory()
        self.opponent = OpponentModel()
        self.stats = PerformanceStats()
        self.difficulty = tk.StringVar(value="Medium")
        self.searching = False
        self.hand_finished = False
        self.latest_result: SearchResult | None = None
        self._search_queue: Queue[tuple[str, object]] = Queue()
        self._search_hand_number: int | None = None
        self._search_difficulty = "Medium"
        self._pages: dict[str, tk.Frame] = {}
        self._nav_buttons: dict[str, ttk.Button] = {}

        self._build_shell()
        self._build_pages()
        self._show_page("Play Game")
        self._new_hand()

    def _build_shell(self) -> None:
        shell = tk.Frame(self, bg=COLORS["background"])
        shell.pack(fill="both", expand=True)
        shell.columnconfigure(0, weight=1)
        shell.rowconfigure(0, weight=1)

        self.sidebar = tk.Frame(shell, bg=COLORS["background"], width=220,
                                highlightthickness=1,
                                highlightbackground=COLORS["border"])
        self.sidebar.grid(row=0, column=0, sticky="ns")
        self.sidebar.grid_propagate(False)
        self.sidebar.grid_remove()

        brand = tk.Frame(self.sidebar, bg=COLORS["background"])
        brand.pack(fill="x", padx=18, pady=(22, 27))
        logo = tk.Canvas(brand, width=38, height=38, bg=COLORS["background"],
                         highlightthickness=0)
        logo.pack(side="left", padx=(0, 10))
        logo.create_oval(2, 2, 36, 36, fill="#12372F",
                         outline=COLORS["emerald"], width=2)
        logo.create_text(19, 18, text="♠", fill=COLORS["emerald"],
                         font=(FONT, 18, "bold"))
        brand_text = tk.Frame(brand, bg=COLORS["background"])
        brand_text.pack(side="left")
        tk.Label(brand_text, text="POKER AI", bg=COLORS["background"],
                 fg=COLORS["text"], font=(FONT, 11, "bold")).pack(anchor="w")
        tk.Label(brand_text, text="EXPECTIMINIMAX LAB", bg=COLORS["background"],
                 fg=COLORS["subtle"], font=(FONT, 7, "bold")).pack(anchor="w", pady=(2, 0))

        tk.Label(self.sidebar, text="WORKSPACE", bg=COLORS["background"],
                 fg=COLORS["subtle"], font=(FONT, 8, "bold")).pack(
                     anchor="w", padx=20, pady=(0, 9))
        for name, icon in NAV_ITEMS:
            button = ttk.Button(
                self.sidebar, text=f"{icon}   {name}",
                command=lambda page=name: self._show_page(page),
                style="Nav.TButton")
            button.pack(fill="x", padx=9, pady=2)
            self._nav_buttons[name] = button

        foot = tk.Frame(self.sidebar, bg=COLORS["background"])
        foot.pack(side="bottom", fill="x", padx=18, pady=18)
        tk.Frame(foot, bg=COLORS["border"], height=1).pack(fill="x", pady=(0, 12))
        tk.Label(foot, text="EDUCATIONAL BUILD", bg=COLORS["background"],
                 fg=COLORS["emerald"], font=(FONT, 8, "bold")).pack(anchor="w")
        tk.Label(foot, text="Virtual points only\nNo wagering or real-money play",
                 bg=COLORS["background"], fg=COLORS["subtle"],
                 font=(FONT, 8), justify="left").pack(anchor="w", pady=(5, 0))

        self.main_area = tk.Frame(shell, bg=COLORS["background"])
        self.main_area.grid(row=0, column=0, sticky="nsew")
        self.main_area.rowconfigure(1, weight=1)
        self.main_area.columnconfigure(0, weight=1)

        topbar = tk.Frame(self.main_area, bg=COLORS["background"],
                          highlightthickness=1,
                          highlightbackground=COLORS["border"])
        topbar.grid(row=0, column=0, sticky="ew")
        topbar.grid_remove()
        self.page_title = tk.Label(topbar, text="Home", bg=COLORS["background"],
                                   fg=COLORS["text"], font=(FONT, 10, "bold"))
        self.page_title.pack(side="left", padx=22, pady=14)
        tk.Label(topbar, text="CSE440  •  AI COURSE PROJECT",
                 bg=COLORS["background"], fg=COLORS["muted"],
                 font=(FONT, 8, "bold")).pack(side="right", padx=22)

        self.content = tk.Frame(self.main_area, bg=COLORS["background"])
        self.content.grid(row=1, column=0, sticky="nsew", padx=0, pady=0)
        self.content.rowconfigure(0, weight=1)
        self.content.columnconfigure(0, weight=1)

    def _build_pages(self) -> None:
        self._pages["Home"] = HomeScreen(self.content, self._show_page, self.stats)
        self._pages["Play Game"] = GameScreen(
            self.content, self._human_action, self._new_hand, self.difficulty,
            self.stats, self.history, lambda: self._show_page("Statistics"))
        self.analysis_screen = AIAnalysisScreen(self.content)
        self._pages["AI Analysis"] = self.analysis_screen
        self.statistics_screen = StatisticsScreen(
            self.content, self.stats,
            lambda: self._show_page("Play Game"))
        self._pages["Statistics"] = self.statistics_screen
        self.history_screen = HistoryScreen(self.content, self.history, self._export)
        self._pages["Game History"] = self.history_screen
        self._pages["About Project"] = AboutScreen(self.content)
        self._pages["How to Play"] = HowToPlayScreen(self.content)

    def _show_page(self, name: str) -> None:
        page = self._pages.get(name)
        if page is None:
            return
        for current in self._pages.values():
            current.pack_forget()
        page.pack(fill="both", expand=True)
        self.page_title.config(text=name)
        for item, button in self._nav_buttons.items():
            button.configure(style="SelectedNav.TButton" if item == name else "Nav.TButton")
        refresh = getattr(page, "refresh", None)
        if callable(refresh):
            refresh()

    def _refresh_game(self) -> None:
        state = self.engine.state
        if state is not None:
            game_screen = self._pages["Play Game"]
            assert isinstance(game_screen, GameScreen)
            game_screen.set_game_state(state, finished=self.hand_finished,
                                       searching=self.searching)

    def _new_hand(self) -> None:
        if self.searching:
            return
        if self.engine.state is not None and not self.hand_finished:
            confirmed = messagebox.askyesno(
                "Start a new hand?",
                "The current hand is not finished. Start a new hand and leave it?",
                parent=self,
            )
            if not confirmed:
                return
        state = self.engine.new_hand()
        self.hand_finished = False
        self.latest_result = None
        self.analysis_screen.set_result(None)
        self.analysis_screen.log.clear()
        game_screen = self._pages["Play Game"]
        assert isinstance(game_screen, GameScreen)
        game_screen.set_ai_result(None)
        if hasattr(game_screen, "console_text"):
            game_screen.console_text.delete("1.0", "end")
        if hasattr(game_screen, "live_log"):
            game_screen.live_log.delete("1.0", "end")
        self.history.add({
            "hand": state.hand_number,
            "round": state.round_name,
            "event": "hand_started",
            "difficulty": self.difficulty.get(),
        })
        self._refresh_game()

    def _human_action(
        self, action: str, raise_amount: int = GameEngine.MIN_RAISE
    ) -> None:
        if self.searching or self.hand_finished:
            return
        state = self.engine.state
        if state is None:
            return
        try:
            self.engine.apply_action(state.human, action, raise_amount)
        except (RuntimeError, ValueError) as error:
            logger.exception("Rejected human action %r", action)
            messagebox.showerror("Action Unavailable", str(error), parent=self)
            return
        self.opponent.observe(action, state.round_name)
        self.history.add({
            "hand": state.hand_number,
            "round": state.round_name,
            "actor": "Human",
            "action": action,
            "human_points": state.human.points,
            "pot": state.pot,
        })
        self._continue_after_action(state.hand_number)

    def _continue_after_action(self, hand_number: int) -> None:
        state = self.engine.state
        if state is None or state.hand_number != hand_number:
            return
        if state.finished:
            self._finish_hand()
        elif state.next_actor == "ai":
            self._start_ai_search(hand_number)
        elif state.next_actor == "human":
            self._refresh_game()
        elif state.round_name == "river":
            self._finish_hand()
        else:
            self.engine.advance_round()
            self._refresh_game()

    def _start_ai_search(self, hand_number: int) -> None:
        state = self.engine.state
        if state is None or state.finished or self.searching:
            return
        if state.hand_number != hand_number:
            return
        self.searching = True
        self._search_hand_number = hand_number
        self._search_difficulty = self.difficulty.get()
        ai_cards = list(state.ai.cards)
        community = list(state.community)
        known_cards = self.engine.known_cards()
        available_actions = self.engine.legal_actions(state.ai)
        opponent = self.opponent
        round_name = state.round_name
        self.analysis_screen.log.clear()
        self.analysis_screen.set_result(None)
        self._refresh_game()

        def search_worker() -> None:
            try:
                algorithm = Expectiminimax(self._search_difficulty)
                result = algorithm.choose_action(
                    ai_cards, community, known_cards, opponent, round_name,
                    event_callback=lambda event: self._search_queue.put(("event", event)),
                    available_actions=available_actions)
            except Exception as error:
                logger.exception("Expectiminimax search failed")
                self._search_queue.put(("error", error))
            else:
                self._search_queue.put(("result", result))

        threading.Thread(target=search_worker, name="expectiminimax-search",
                         daemon=True).start()
        self.after(30, self._drain_search_queue)

    def _drain_search_queue(self) -> None:
        while True:
            try:
                kind, payload = self._search_queue.get_nowait()
            except Empty:
                break
            if kind == "event":
                event = payload
                if isinstance(event, dict):
                    self.analysis_screen.append_event(event)
            elif kind == "error":
                self.searching = False
                state = self.engine.state
                if state is not None:
                    state.status = "AI search failed. You may retry or start a new hand."
                self._refresh_game()
                messagebox.showerror("AI Search Error", str(payload), parent=self)
                return
            elif kind == "result":
                if isinstance(payload, SearchResult):
                    try:
                        self._apply_ai_result(payload)
                    except (RuntimeError, ValueError) as error:
                        self.searching = False
                        logger.exception("Could not apply AI result")
                        state = self.engine.state
                        if state is not None:
                            state.status = f"AI action could not be applied: {error}"
                        self._refresh_game()
                        messagebox.showerror("AI Action Error", str(error), parent=self)
                else:
                    self.searching = False
                    logger.error("AI worker returned an invalid result: %r", payload)
                    messagebox.showerror(
                        "AI Search Error", "The AI returned an invalid result.",
                        parent=self)
                return
        if self.searching and self.winfo_exists():
            self.after(30, self._drain_search_queue)

    def _apply_ai_result(self, result: SearchResult) -> None:
        state = self.engine.state
        self.searching = False
        if state is None or state.hand_number != self._search_hand_number:
            self._refresh_game()
            return
        self.latest_result = result
        self.engine.apply_action(
            state.ai, result.action,
            raise_amount=self.engine.MIN_RAISE if result.action == "raise" else 0,
        )
        game_screen = self._pages["Play Game"]
        assert isinstance(game_screen, GameScreen)
        game_screen.set_ai_result(result)
        self.history.add({
            "hand": state.hand_number,
            "round": state.round_name,
            "actor": "AI",
            "action": result.action,
            "ai_points": state.ai.points,
            "pot": state.pot,
            "decision_ms": round(result.decision_time_ms, 2),
            "nodes": result.nodes,
            "node_counts": result.node_counts,
            "depth": result.depth,
            "simulations": result.simulations,
            "utility": round(result.utility, 4),
            "action_utilities": result.action_utilities,
            "difficulty": self._search_difficulty,
        })
        self.stats.record_decision(
            result.decision_time_ms, result.nodes, result.depth, result.simulations,
            difficulty=self._search_difficulty, action=result.action,
            utility=result.utility)
        self.analysis_screen.set_result(result)

        self._continue_after_action(state.hand_number)

    def _finish_hand(self) -> None:
        if self.hand_finished:
            return
        state = self.engine.state
        pot_before_settlement = state.pot if state is not None else 0
        try:
            winner, human_name, ai_name = self.engine.settle_showdown()
        except (RuntimeError, ValueError) as error:
            logger.exception("Could not settle hand")
            messagebox.showerror("Hand Could Not Finish", str(error), parent=self)
            return
        self.hand_finished = True
        self.stats.record_result(winner)
        state = self.engine.state
        if state is None:
            return
        self.history.add({
            "hand": state.hand_number,
            "event": "hand_result",
            "result": winner,
            "human_hand": human_name,
            "ai_hand": ai_name,
            "human_points": state.human.points,
            "ai_points": state.ai.points,
            "pot": pot_before_settlement,
        })
        self._refresh_game()
        if "Statistics" in self._pages:
            self.statistics_screen.refresh()
        if "Game History" in self._pages:
            self.history_screen.refresh()

    def _export(self, extension: str) -> None:
        if extension == "csv":
            path = filedialog.asksaveasfilename(
                defaultextension=".csv", filetypes=[("CSV", "*.csv")])
            if not path:
                return
            exporter = self.history.export_csv
        else:
            path = filedialog.asksaveasfilename(
                defaultextension=".json", filetypes=[("JSON", "*.json")])
            if not path:
                return
            exporter = self.history.export_json
        try:
            result = exporter(path)
        except OSError as error:
            messagebox.showerror("Export Failed", str(error), parent=self)
        else:
            messagebox.showinfo("Export Complete", f"Saved {result}", parent=self)


__all__ = ["PokerApp"]
