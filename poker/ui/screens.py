"""Reusable screen and chart views for the poker simulator."""

import tkinter as tk
from math import cos, pi
from tkinter import ttk

from ..expectiminimax import DIFFICULTIES, SearchResult
from ..game_engine import GameState
from ..statistics import PerformanceStats
from .components import (HoverButton, MetricCard, Panel, ScrollableText,
                        Tooltip, rounded_polygon)
from .theme import COLORS, FONT, MONO_FONT


def table_card_layout(width: float, height: float) -> dict[str, tuple[float, float, float, float]]:
    """Return card-row rectangles sized to fit common desktop and compact views."""
    width = max(320.0, width)
    height = max(320.0, height)
    card_width = min(64.0, (width - 64.0) / 5, height * .16 / 1.43)
    card_width = max(30.0, card_width)
    card_height = card_width * 1.43
    gap = max(4.0, min(9.0, width * .012))

    def row(y: float, count: int) -> tuple[float, float, float, float]:
        row_width = count * card_width + max(0, count - 1) * gap
        left = (width - row_width) / 2
        return left, y, left + row_width, y + card_height

    return {
        "ai_cards": row(height * .22, 2),
        "community_cards": row(height * .42, 5),
        "human_cards": row(height * .70, 2),
        "pot": (0.0, height * .64 - 7, width, height * .64 + 7),
        "card_size": (card_width, card_height, gap, gap),
    }


class Page(tk.Frame):
    """Base screen container with a common dark background."""

    def __init__(self, master, **kwargs) -> None:
        super().__init__(master, bg=COLORS["background"], **kwargs)


class HomeScreen(Page):
    def __init__(self, master, on_navigate, stats: PerformanceStats) -> None:
        super().__init__(master)
        self.on_navigate = on_navigate
        self.stats = stats
        self._build()

    def _build(self) -> None:
        hero = Panel(self, padding=30)
        hero.pack(fill="x", pady=(0, 16))
        tk.Label(hero.content, text="CSE440  /  ARTIFICIAL INTELLIGENCE",
                 bg=COLORS["surface"], fg=COLORS["emerald"],
                 font=(FONT, 9, "bold")).pack(anchor="w")
        tk.Label(hero.content, text="Poker AI Simulator",
                 bg=COLORS["surface"], fg=COLORS["text"],
                 font=(FONT, 30, "bold")).pack(anchor="w", pady=(8, 2))
        tk.Label(hero.content, text="Powered by Expectiminimax",
                 bg=COLORS["surface"], fg=COLORS["cyan"],
                 font=(FONT, 16)).pack(anchor="w")
        tk.Label(hero.content,
                 text="Explore how an AI weighs actions, uncertain cards, and an "
                      "adversarial opponent — one decision at a time.",
                 bg=COLORS["surface"], fg=COLORS["muted"],
                 font=(FONT, 11), wraplength=750, justify="left"
                 ).pack(anchor="w", pady=(13, 18))
        HoverButton(hero.content, "Play a hand  →",
                    lambda: self.on_navigate("Play Game"), primary=True
                    ).pack(anchor="w")

        row = tk.Frame(self, bg=COLORS["background"])
        row.pack(fill="both", expand=True)
        for column in range(3):
            row.columnconfigure(column, weight=1, uniform="home")
        concepts = [
            ("01", "MAX", "The AI compares available actions and keeps the one "
             "with the highest expected utility.", COLORS["emerald"]),
            ("02", "CHANCE", "Unknown community cards are sampled and averaged "
             "with their outcome probabilities.", COLORS["cyan"]),
            ("03", "MIN", "An adversarial response models the least favorable "
             "opponent action.", COLORS["red"]),
        ]
        for column, (number, title, description, color) in enumerate(concepts):
            panel = Panel(row, padding=18)
            panel.grid(row=0, column=column, sticky="nsew",
                       padx=(0 if column == 0 else 8, 0 if column == 2 else 8))
            tk.Label(panel.content, text=number, bg=COLORS["surface"],
                     fg=color, font=(MONO_FONT, 11, "bold")).pack(anchor="w")
            tk.Label(panel.content, text=title, bg=COLORS["surface"],
                     fg=COLORS["text"], font=(FONT, 18, "bold")).pack(
                         anchor="w", pady=(12, 8))
            tk.Label(panel.content, text=description, bg=COLORS["surface"],
                     fg=COLORS["muted"], font=(FONT, 10), wraplength=240,
                     justify="left").pack(anchor="w")

        note = tk.Label(self, text="EDUCATIONAL SIMULATOR  •  VIRTUAL POINTS ONLY  •  NO REAL-MONEY GAMBLING",
                        bg=COLORS["background"], fg=COLORS["subtle"],
                        font=(FONT, 8, "bold"))
        note.pack(anchor="w", pady=(13, 2))

    def refresh(self) -> None:
        return


class PokerTable(tk.Canvas):
    """Canvas-rendered oval table, player areas, community slots, and cards."""

    def __init__(self, master, **kwargs) -> None:
        super().__init__(master, bg=COLORS["background"], highlightthickness=0,
                         height=470, **kwargs)
        self.state: GameState | None = None
        self.finished = False
        self.searching = False
        self.spinner = ""
        self._last_community_count = 0
        self._animation_indices: set[int] = set()
        self._animation_frame = 8
        self._flip_frame = 8
        self.bind("<Configure>", self._on_configure)

    def _on_configure(self, event) -> None:
        del event
        self.redraw()

    def set_state(self, state: GameState, *, finished: bool, searching: bool,
                  spinner: str = "") -> None:
        previous_count = self._last_community_count
        was_revealed = getattr(self, "reveal_ai", False)
        self.state = state
        self.finished = finished
        self.searching = searching
        self.spinner = spinner
        new_count = len(state.community)
        if new_count > previous_count:
            self._animation_indices = set(range(previous_count, new_count))
            self._animation_frame = 0
            self.after(22, self._advance_deal_animation)
        else:
            self._animation_indices.clear()
        self._last_community_count = new_count
        self.reveal_ai = finished and not state.human.folded and not state.ai.folded
        if self.reveal_ai and not was_revealed:
            self._flip_frame = 0
            self.after(25, self._advance_flip_animation)
        self.redraw()

    def _advance_deal_animation(self) -> None:
        if not self.winfo_exists():
            return
        self._animation_frame += 1
        self.redraw()
        if self._animation_frame < 8:
            self.after(22, self._advance_deal_animation)
        else:
            self._animation_indices.clear()

    def _advance_flip_animation(self) -> None:
        if not self.winfo_exists():
            return
        self._flip_frame += 1
        self.redraw()
        if self._flip_frame < 8:
            self.after(25, self._advance_flip_animation)

    def redraw(self) -> None:
        self.delete("all")
        if self.state is None:
            return
        width = max(320, self.winfo_width())
        height = max(320, self.winfo_height())
        cx, cy = width / 2, height / 2
        left, top = width * .035, height * .035
        right, bottom = width * .965, height * .965

        self.create_oval(left + 8, top + 18, right + 8, bottom + 18,
                         fill="#030609", outline="")
        self.create_oval(left, top + 9, right, bottom + 9,
                         fill="#071C17", outline="#102B23", width=2)
        self.create_oval(left + 5, top + 3, right - 5, bottom - 4,
                         fill="#063C30", outline="#C79A3B", width=3)
        self.create_oval(left + 15, top + 13, right - 15, bottom - 14,
                         fill=COLORS["table"], outline="#0A7656", width=2)
        self.create_oval(left + 28, top + 25, right - 28, bottom - 26,
                         outline="#2BA67D", width=1)
        self._draw_stage_indicator(cx, top + height * .045, width)

        self._draw_player(cx, height * .13, "AI OPPONENT",
                          self.state.ai.points, COLORS["cyan"],
                          self.searching, self.spinner, width)
        self._draw_player(cx, height * .91, "YOU",
                          self.state.human.points, COLORS["emerald"],
                          not self.searching and not self.finished, "", width)

        layout = table_card_layout(width, height)
        card_w, card_h, gap, _ = layout["card_size"]
        ai_y = layout["ai_cards"][1]
        human_y = layout["human_cards"][1]
        ai_revealed = getattr(self, "reveal_ai", False)
        flipping = ai_revealed and self._flip_frame < 8
        self._draw_card_row(
            self.state.ai.cards, cx, ai_y, card_w, card_h,
            face_down=not ai_revealed,
            flip_progress=self._flip_frame if flipping else None,
            gap=gap)

        community_y = layout["community_cards"][1]
        community_count = 5
        row_width = community_count * card_w + (community_count - 1) * gap
        start_x = cx - row_width / 2
        for index in range(community_count):
            x = start_x + index * (card_w + gap)
            if index < len(self.state.community):
                card_y = community_y
                if index in self._animation_indices and self._animation_frame < 8:
                    progress = self._animation_frame / 8
                    progress = 1 - (1 - progress) ** 3
                    card_y = cy + (community_y - cy) * progress
                self._draw_card(self.state.community[index], x, card_y,
                                card_w, card_h)
            else:
                rounded_polygon(self, x, community_y, x + card_w,
                                community_y + card_h, 8, fill="#064434",
                                outline="#2F7F67", width=1)
                self.create_text(x + card_w / 2, community_y + card_h / 2,
                                 text="·", fill="#6BAE98", font=(FONT, 18))
        pot_text = f"VIRTUAL POT   {self.state.pot}"
        self.create_text(cx, (layout["pot"][1] + layout["pot"][3]) / 2, text=pot_text,
                         fill=COLORS["gold"], font=(FONT, 9, "bold"),
                         tags=("virtual-pot",))

        self._draw_card_row(self.state.human.cards, cx, human_y, card_w, card_h,
                            gap=gap)

    def _draw_stage_indicator(self, cx: float, y: float, width: float) -> None:
        labels = ("PRE-FLOP", "FLOP", "TURN", "RIVER")
        try:
            active_index = ("preflop", "flop", "turn", "river").index(
                self.state.round_name.lower())
        except ValueError:
            active_index = 0
        group_width = min(width * .68, 440)
        gap = group_width / 4
        start = cx - group_width / 2 + gap / 2
        line_start = start
        line_end = start + gap * 3
        self.create_line(line_start, y, line_end, y, fill="#397A63", width=2)
        for index, label in enumerate(labels):
            x = start + gap * index
            active = index == active_index
            passed = index < active_index
            color = COLORS["gold"] if active else COLORS["emerald"] if passed else "#749184"
            self.create_oval(x - 5, y - 5, x + 5, y + 5,
                             fill=color if (active or passed) else "#0D5A44",
                             outline=color, width=2 if active else 1)
            self.create_text(x, y + 12, text=label, fill=color,
                             font=(FONT, 7, "bold" if active else "normal"))

    def _draw_player(self, cx: float, y: float, name: str, points: int,
                     accent: str, active: bool, spinner: str,
                     width: float) -> None:
        radius = max(11, min(16, width * .025))
        self.create_oval(cx - radius, y - radius, cx + radius, y + radius,
                         fill="#0B2721" if active else "#12212A",
                         outline=accent if active else "#446052", width=2)
        self.create_text(cx, y, text="AI" if name.startswith("AI") else "♟",
                         fill=accent if active else COLORS["muted"],
                         font=(FONT, 8, "bold"))
        label = f"{name}   •   {points:,} PTS"
        if spinner:
            label = f"{spinner}  {label}  •  THINKING"
        self.create_text(cx, y + radius + 8, text=label,
                         fill=accent if active else COLORS["text"],
                         font=(FONT, 8, "bold"))

    def _draw_card_row(self, cards, cx: float, y: float, card_w: float,
                       card_h: float, *, face_down: bool = False,
                       flip_progress: int | None = None,
                       gap: float | None = None) -> None:
        count = len(cards)
        gap = gap if gap is not None else max(4, min(9, card_w * .13))
        total = count * card_w + max(0, count - 1) * gap
        start = cx - total / 2
        for index, card in enumerate(cards):
            x = start + index * (card_w + gap)
            scaled_face_down = face_down
            scale = 1.0
            if flip_progress is not None:
                scale = abs(cos(flip_progress * pi / 8))
                scaled_face_down = flip_progress < 4
            self._draw_card(card, x, y, card_w, card_h,
                            face_down=scaled_face_down, horizontal_scale=scale)

    def _draw_card(self, card, x: float, y: float, width: float, height: float,
                   *, face_down: bool = False,
                   horizontal_scale: float = 1.0) -> None:
        draw_width = max(2, width * horizontal_scale)
        x += (width - draw_width) / 2
        width = draw_width
        rounded_polygon(self, x + 3, y + 5, x + width + 3, y + height + 5,
                        8, fill="#02130E", outline="")
        rounded_polygon(self, x, y, x + width, y + height, 8,
                        fill="#FFFFFF", outline="#D5DFE6", width=1)
        if face_down:
            rounded_polygon(self, x + 5, y + 5, x + width - 5,
                            y + height - 5, 6, fill="#123E37",
                            outline="#10B981", width=1)
            self.create_text(x + width / 2, y + height / 2, text="♠",
                             fill="#49D6A0", font=(FONT, 22, "bold"))
            return
        red = card.suit.value in ("♦", "♥")
        ink = "#BD3F4A" if red else "#15232A"
        rank = {11: "J", 12: "Q", 13: "K", 14: "A"}.get(card.rank, str(card.rank))
        self.create_text(x + 8, y + 9, text=rank, anchor="nw", fill=ink,
                         font=(FONT, max(7, int(width * .18)), "bold"))
        self.create_text(x + 8, y + 25, text=card.suit.value, anchor="nw",
                         fill=ink, font=(FONT, max(7, int(width * .17)), "bold"))
        self.create_text(x + width / 2, y + height / 2 + 3,
                         text=card.suit.value, fill=ink,
                         font=(FONT, max(13, int(width * .42)), "bold"))


class GameScreen(Page):
    def __init__(self, master, on_action, on_new_hand,
                 difficulty: tk.StringVar, stats: PerformanceStats | None = None,
                 history=None, on_statistics=None) -> None:
        super().__init__(master)
        self.on_action = on_action
        self.on_new_hand = on_new_hand
        self.difficulty = difficulty
        self.stats = stats or PerformanceStats()
        self.history = history
        self.on_statistics = on_statistics
        self.finished = False
        self.searching = False
        self.spinner_index = 0
        self.spinner_frames = ("◌", "◔", "◑", "◕")
        self.ai_metrics: dict[str, tk.Label] = {}
        self.action_utility_label: tk.Label | None = None
        self.legal_hint_label: tk.Label | None = None
        self.turn_label: tk.Label | None = None
        self.stage_label: tk.Label | None = None
        self.available_actions_label: tk.Label | None = None
        self.next_step_label: tk.Label | None = None
        self.scroll_canvas: tk.Canvas | None = None
        self._console_status_key: str | None = None
        self._build()

    def _build(self) -> None:
        self.configure(bg="#050B10")

        top = tk.Frame(self, bg="#050B10", height=38)
        top.pack(fill="x", pady=(8, 6), padx=10)
        top.pack_propagate(False)
        tk.Label(top, text="Poker AI Simulator - Expectiminimax",
                 bg="#050B10", fg="#F4F7FA",
                 font=(FONT, 10, "bold")).pack(side="left")

        controls = tk.Frame(self, bg="#050B10", height=58)
        controls.pack(side="bottom", fill="x", padx=10, pady=(6, 8))
        controls.pack_propagate(False)

        def make_button(parent, text, command, bg, fg="#FFFFFF", width=None):
            button = tk.Button(parent, text=text, command=command,
                               bg=bg, fg=fg, activebackground=bg,
                               activeforeground=fg, relief="flat",
                               font=(FONT, 10, "bold"),
                               padx=12, pady=7, bd=0)
            if width:
                button.configure(width=width)
            button.pack(side="left", padx=(0, 5))
            return button

        self.new_button = make_button(controls, "New Game", self.on_new_hand, "#4A86C5")

        tk.Label(controls, text="Difficulty:", bg="#050B10", fg="#E7EEF4",
                 font=(FONT, 10)).pack(side="left", padx=(16, 5))
        self.difficulty_buttons = {}
        for name, color in (("Easy", "#2E6F62"), ("Medium", "#7A5A2A"), ("Hard", "#B82D28")):
            button = make_button(controls, name, lambda value=name: self._select_difficulty(value),
                                 color, width=8)
            self.difficulty_buttons[name] = button

        self.action_buttons = {}
        button_configs = (
            ("fold", "Fold", "#B82D28"),
            ("check", "Check", "#3E7EDB"),
            ("call", "Call", "#2B66A8"),
            ("raise", "Raise", "#4DA65D"),
        )
        for action, label, color in button_configs:
            button = make_button(controls, label,
                                 lambda value=action: self._submit_action(value),
                                 color)
            self.action_buttons[action] = button
        self.action_button_parent = controls

        tk.Label(controls, text="Raise $", bg="#050B10", fg="#E7EEF4",
                 font=(FONT, 9, "bold")).pack(side="left", padx=(8, 3))
        self.raise_amount = tk.IntVar(value=20)
        self.raise_spin = tk.Spinbox(
            controls, from_=20, to=1000, textvariable=self.raise_amount,
            width=4, justify="center", bg="#F3F3F3", fg="#111111",
            buttonbackground="#DDDDDD", relief="flat",
            font=(MONO_FONT, 10, "bold"))
        self.raise_spin.pack(side="left", padx=(0, 12), pady=8)

        self.tournament_button = make_button(
            controls, "Start Tournament", self.on_new_hand, "#8E42A1")
        self.statistics_button = make_button(
            controls, "View Statistics",
            self.on_statistics if self.on_statistics else lambda: None,
            "#167B72")

        middle = tk.Frame(self, bg="#050B10")
        middle.pack(fill="both", expand=True, padx=10)

        table_row = tk.Frame(middle, bg="#050B10")
        table_row.pack(fill="both", expand=True)

        table_panel = tk.Frame(table_row, bg="#08291F",
                               highlightthickness=1, highlightbackground="#1A5B49")
        table_panel.pack(side="left", fill="both", expand=True)
        self.table = PokerTable(table_panel)
        self.table.pack(fill="both", expand=True)

        side = tk.Frame(table_row, bg="#050B10", width=250)
        side.pack(side="right", fill="y", padx=(10, 0))
        side.pack_propagate(False)

        table_info = tk.Frame(side, bg="#07182A",
                              highlightthickness=1, highlightbackground="#1E3A52")
        table_info.pack(fill="x", pady=(0, 8), ipady=8)
        tk.Label(table_info, text="TABLE", bg="#07182A", fg="#6ECFAD",
                 font=(FONT, 10, "bold")).pack(pady=(8, 4))
        self.table_pot_label = tk.Label(table_info, text="Pot: $0",
                                        bg="#07182A", fg="#F5C451",
                                        font=(FONT, 12, "bold"))
        self.table_pot_label.pack(pady=4)
        self.table_ai_label = tk.Label(table_info, text="AI: $100",
                                       bg="#07182A", fg="#6ECFAD",
                                       font=(MONO_FONT, 9))
        self.table_ai_label.pack(pady=2)
        self.table_human_label = tk.Label(table_info, text="You: $100",
                                          bg="#07182A", fg="#6ECFAD",
                                          font=(MONO_FONT, 9))
        self.table_human_label.pack(pady=(2, 8))

        session = tk.Frame(side, bg="#07182A",
                           highlightthickness=1, highlightbackground="#1E3A52")
        session.pack(fill="both", expand=True)
        tk.Label(session, text="SESSION STATS", bg="#07182A", fg="#6ECFAD",
                 font=(FONT, 10, "bold")).pack(pady=(8, 8))
        self.session_stats = {}
        for key, label in (
            ("hands", "Hands Played"),
            ("avg_pot", "Avg Pot"),
            ("human", "You Wins"),
            ("ai", "AI Wins"),
            ("ties", "Ties"),
        ):
            row = tk.Frame(session, bg="#07182A")
            row.pack(fill="x", padx=12, pady=3)
            tk.Label(row, text=label, bg="#07182A", fg="#A7B4C2",
                     font=(FONT, 8)).pack(side="left")
            value = tk.Label(row, text="0", bg="#07182A", fg="#F4F7FA",
                             font=(MONO_FONT, 9, "bold"))
            value.pack(side="right")
            self.session_stats[key] = value

        bottom_logs = tk.Frame(middle, bg="#050B10", height=130)
        bottom_logs.pack(fill="x", pady=(8, 0))
        bottom_logs.pack_propagate(False)
        bottom_logs.columnconfigure(0, weight=1)
        bottom_logs.columnconfigure(1, weight=1)

        console = tk.Frame(bottom_logs, bg="#050B10",
                           highlightthickness=1, highlightbackground="#1E3A52")
        console.grid(row=0, column=0, sticky="nsew", padx=(0, 5))
        self.status_label = tk.Label(console, text="Waiting for action",
                                     bg="#050B10", fg="#E7EEF4",
                                     font=(MONO_FONT, 8), anchor="w", justify="left")
        self.status_label.pack(fill="x", padx=6, pady=(5, 2))
        self.console_text = tk.Text(console, height=5, wrap="word",
                                    bg="#050B10", fg="#D8E5EC",
                                    insertbackground="#D8E5EC", relief="flat",
                                    borderwidth=0, font=(MONO_FONT, 8))
        self.console_text.pack(fill="both", expand=True, padx=6, pady=(0, 5))

        live = tk.Frame(bottom_logs, bg="#050B10",
                        highlightthickness=1, highlightbackground="#1E3A52")
        live.grid(row=0, column=1, sticky="nsew")
        tk.Label(live, text="LIVE DECISION LOG", bg="#050B10", fg="#6ECFAD",
                 font=(FONT, 9, "bold")).pack(anchor="w", padx=6, pady=(5, 2))
        self.live_log = tk.Text(live, height=5, wrap="none",
                                bg="#050B10", fg="#D8E5EC", relief="flat",
                                borderwidth=0, font=(MONO_FONT, 8))
        self.live_log.pack(fill="both", expand=True, padx=6, pady=(0, 5))

        self.turn_label = tk.Label(
            top, text="YOUR TURN", bg="#050B10", fg="#55D59D",
            font=(FONT, 9, "bold"))
        self.turn_label.pack(side="right")
        self.stage_label = tk.Label(
            top, text="STAGE: PRE-FLOP", bg="#050B10", fg="#F5C451",
            font=(FONT, 9, "bold"))
        self.stage_label.pack(side="right", padx=(0, 16))
        self.spinner_label = tk.Label(top, text="", bg="#050B10", fg="#22D3EE",
                                      font=(FONT, 9, "bold"))
        self.spinner_label.pack(side="right", padx=(0, 16))
        self.available_actions_label = None
        self.next_step_label = None
        self.legal_hint_label = None
        self._style_difficulty_buttons()

    def _submit_action(self, action: str) -> None:
        if action == "raise":
            self.on_action(action, int(self.raise_amount.get()))
        else:
            self.on_action(action)

    def _build_legacy(self) -> None:
        controls_panel = Panel(self, padding=10)
        self.controls_panel = controls_panel
        controls_panel.pack(side="bottom", fill="x", pady=(8, 0))
        control_content = controls_panel.content
        control_header = tk.Frame(control_content, bg=COLORS["surface"])
        control_header.pack(fill="x")
        tk.Label(control_header, text="PLAYER CONTROLS",
                 bg=COLORS["surface"], fg=COLORS["text"],
                 font=(FONT, 9, "bold")).pack(side="left")
        self.stage_label = tk.Label(
            control_header, text="STAGE  ·  PRE-FLOP",
            bg=COLORS["surface"], fg=COLORS["gold"],
            font=(FONT, 9, "bold"))
        self.stage_label.pack(side="left", padx=(16, 0))
        self.turn_label = tk.Label(
            control_header, text="YOUR TURN",
            bg=COLORS["surface"], fg=COLORS["emerald"],
            font=(FONT, 9, "bold"))
        self.turn_label.pack(side="right")

        self.status_label = tk.Label(
            control_content, text="Preflop: choose an action",
            bg=COLORS["surface"], fg=COLORS["muted"],
            font=(FONT, 8), anchor="w", justify="left")
        self.status_label.pack(fill="x", pady=(5, 0))
        self.next_step_label = tk.Label(
            control_content, text="Choose an action. The AI responds after you.",
            bg=COLORS["surface"], fg=COLORS["text"],
            font=(FONT, 8), anchor="w", justify="left", wraplength=950)
        self.next_step_label.pack(fill="x", pady=(3, 0))
        self.available_actions_label = tk.Label(
            control_content, text="Available actions: CHECK · CALL · RAISE · FOLD",
            bg=COLORS["surface"], fg=COLORS["cyan"],
            font=(FONT, 8, "bold"), anchor="w")
        self.available_actions_label.pack(fill="x", pady=(3, 7))

        controls = tk.Frame(control_content, bg=COLORS["surface"])
        controls.pack(fill="x")
        self.action_buttons: dict[str, ttk.Button] = {}
        for action in ("Check", "Call", "Raise", "Fold"):
            style = "Primary.TButton" if action in ("Check", "Call", "Raise") else "TButton"
            button = ttk.Button(controls, text=action.upper(),
                                command=lambda value=action.lower(): self.on_action(value),
                                style=style)
            button.pack(side="left", padx=(0, 7), ipadx=5)
            self.action_buttons[action.lower()] = button
            Tooltip(button, {
                "Check": "Continue this stage without spending virtual points.",
                "Call": "Continue and spend 1 virtual point.",
                "Raise": "Continue and spend 3 virtual points.",
                "Fold": "End this hand; the other player wins the virtual pot.",
            }[action])
        self.new_button = ttk.Button(
            controls, text="NEW HAND", command=self.on_new_hand)
        self.new_button.pack(side="right", padx=(7, 0), ipadx=5)

        scroll_frame = tk.Frame(self, bg=COLORS["background"])
        scroll_frame.pack(fill="both", expand=True)
        self.scroll_canvas = tk.Canvas(
            scroll_frame, bg=COLORS["background"], highlightthickness=0,
            yscrollincrement=24)
        scrollbar = ttk.Scrollbar(
            scroll_frame, orient="vertical", command=self.scroll_canvas.yview)
        self.scroll_canvas.configure(yscrollcommand=scrollbar.set)
        self.scroll_canvas.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")
        content = tk.Frame(self.scroll_canvas, bg=COLORS["background"])
        content_window = self.scroll_canvas.create_window(
            (0, 0), window=content, anchor="nw")
        content.bind(
            "<Configure>",
            self._update_scroll_region)
        self.scroll_canvas.bind(
            "<Configure>",
            lambda event: self.scroll_canvas.itemconfigure(
                content_window, width=event.width))
        self.bind_all("<MouseWheel>", self._scroll_on_mousewheel, add="+")

        header = tk.Frame(content, bg=COLORS["background"])
        header.pack(fill="x", pady=(0, 12))
        title_box = tk.Frame(header, bg=COLORS["background"])
        title_box.pack(side="left")
        tk.Label(title_box, text="TABLE  /  LIVE SESSION", bg=COLORS["background"],
                 fg=COLORS["emerald"], font=(FONT, 8, "bold")).pack(anchor="w")
        tk.Label(title_box, text="Play Game", bg=COLORS["background"],
                 fg=COLORS["text"], font=(FONT, 22, "bold")).pack(anchor="w")
        difficulty_panel = Panel(content, padding=10)
        difficulty_panel.pack(fill="x", pady=(0, 12))
        tk.Label(difficulty_panel.content, text="SEARCH PROFILE",
                 bg=COLORS["surface"], fg=COLORS["muted"],
                 font=(FONT, 8, "bold")).pack(side="left", padx=(2, 15))
        self.difficulty_buttons: dict[str, ttk.Button] = {}
        descriptions = {
            "Easy": "Beginner AI",
            "Medium": "Balanced AI",
            "Hard": "Advanced AI",
        }
        for name, config in DIFFICULTIES.items():
            label = (f"{name.upper()}  ·  {descriptions[name]}   "
                     f"Depth {config['depth']}  /  {config['chance_samples']} samples")
            button = ttk.Button(difficulty_panel.content, text=label,
                                command=lambda value=name: self._select_difficulty(value))
            button.pack(side="left", padx=4, fill="x", expand=True)
            self.difficulty_buttons[name] = button
        table_row = tk.Frame(content, bg=COLORS["background"])
        table_row.pack(fill="both", expand=True, pady=(0, 12))
        table_panel = Panel(table_row, padding=9)
        table_panel.pack(side="left", fill="both", expand=True, padx=(0, 10))
        self.table = PokerTable(table_panel.content)
        self.table.pack(fill="both", expand=True)
        dashboard = Panel(table_row, padding=14, width=250)
        dashboard.pack(side="right", fill="y")
        dashboard.pack_propagate(False)
        tk.Label(dashboard.content, text="AI DECISION", bg=COLORS["surface"],
                 fg=COLORS["cyan"], font=(FONT, 8, "bold")).pack(anchor="w")
        tk.Label(dashboard.content, text="Live analysis", bg=COLORS["surface"],
                 fg=COLORS["text"], font=(FONT, 14, "bold")).pack(
                     anchor="w", pady=(5, 14))
        self.current_profile_label = tk.Label(
            dashboard.content, text="", bg=COLORS["surface"],
            fg=COLORS["emerald"], font=(FONT, 8, "bold"))
        self.current_profile_label.pack(anchor="w", pady=(0, 7))
        self._style_difficulty_buttons()
        for key, label in (
            ("action", "Selected action"),
            ("utility", "Expected utility"),
            ("depth", "Search depth"),
            ("nodes", "Search nodes"),
            ("outcomes", "Chance outcomes"),
            ("time", "Decision time"),
        ):
            item = tk.Frame(dashboard.content, bg=COLORS["surface"])
            item.pack(fill="x", pady=5)
            tk.Label(item, text=label, bg=COLORS["surface"],
                     fg=COLORS["muted"], font=(FONT, 8)).pack(side="left")
            value = tk.Label(item, text="—", bg=COLORS["surface"],
                             fg=COLORS["text"], font=(FONT, 10, "bold"))
            value.pack(side="right", padx=(5, 0))
            self.ai_metrics[key] = value
        tk.Frame(dashboard.content, bg=COLORS["border"], height=1).pack(
            fill="x", pady=11)
        tk.Label(dashboard.content, text="ACTION UTILITIES", bg=COLORS["surface"],
                 fg=COLORS["muted"], font=(FONT, 8, "bold")).pack(anchor="w")
        self.action_utility_label = tk.Label(
            dashboard.content, text="Waiting for AI decision.",
            bg=COLORS["surface"], fg=COLORS["subtle"],
            font=(MONO_FONT, 8), justify="left")
        self.action_utility_label.pack(anchor="w", pady=(8, 0))
        Tooltip(dashboard, "These values are returned by the real Expectiminimax search.")

        self.spinner_label = tk.Label(control_header, text="", bg=COLORS["surface"],
                                      fg=COLORS["cyan"], font=(FONT, 10, "bold"))
        self.spinner_label.pack(side="right", padx=(8, 0))
        self.legal_hint_label = tk.Label(
            control_content, text="CHECK is free · CALL costs 1 virtual point · "
            "RAISE costs 3 virtual points",
            bg=COLORS["surface"], fg=COLORS["muted"], font=(FONT, 8))
        self.legal_hint_label.pack(anchor="w", pady=(6, 0))

    def _scroll_on_mousewheel(self, event) -> str | None:
        canvas = self.scroll_canvas
        if canvas is None or not canvas.winfo_viewable():
            return None
        left, top = canvas.winfo_rootx(), canvas.winfo_rooty()
        right, bottom = left + canvas.winfo_width(), top + canvas.winfo_height()
        if not (left <= event.x_root <= right and top <= event.y_root <= bottom):
            return None
        if event.delta:
            canvas.yview_scroll(int(-event.delta / 120), "units")
        return "break"

    def _update_scroll_region(self, event) -> None:
        del event
        if self.scroll_canvas is not None:
            self.scroll_canvas.configure(
                scrollregion=self.scroll_canvas.bbox("all"))

    def _select_difficulty(self, value: str) -> None:
        self.difficulty.set(value)
        self._style_difficulty_buttons()

    def _style_difficulty_buttons(self) -> None:
        for name, button in self.difficulty_buttons.items():
            if name == self.difficulty.get():
                button.configure(relief="sunken")
            else:
                button.configure(relief="flat")
        settings = DIFFICULTIES[self.difficulty.get()]
        if hasattr(self, "current_profile_label") and self.current_profile_label is not None:
            self.current_profile_label.config(
                text=f"{self.difficulty.get().upper()}  ·  DEPTH {settings['depth']}  ·  "
                     f"{settings['chance_samples']} SAMPLES")

    def set_game_state(self, state: GameState, *, finished: bool,
                       searching: bool) -> None:
        self.finished = finished
        self.searching = searching
        spinner = self.spinner_frames[self.spinner_index] if searching else ""
        self.table.set_state(state, finished=finished, searching=searching,
                             spinner=spinner)
        self.status_label.config(text=state.status)
        if hasattr(self, "console_text"):
            status_key = f"{state.round_name}:{state.status}"
            if status_key != self._console_status_key:
                self._console_status_key = status_key
                self.console_text.insert(
                    "end", f"{state.round_name.title()}: {state.status}\n")
                self.console_text.see("end")
        if hasattr(self, "table_pot_label"):
            self.table_pot_label.config(text=f"Pot: ${state.pot}")
            self.table_ai_label.config(text=f"AI Opponent: ${state.ai.points}")
            self.table_human_label.config(text=f"You: ${state.human.points}")
        if hasattr(self, "session_stats"):
            summary = self.stats.summary()
            pots = [
                record["pot"] for record in (self.history.records if self.history else [])
                if record.get("event") == "hand_result" and isinstance(record.get("pot"), int)
            ]
            avg_pot = sum(pots) / len(pots) if pots else 0.0
            self.session_stats["hands"].config(text=str(summary["games_played"]))
            self.session_stats["avg_pot"].config(text=f"${avg_pot:.1f}")
            self.session_stats["human"].config(text=str(summary["human_wins"]))
            self.session_stats["ai"].config(text=str(summary["ai_wins"]))
            self.session_stats["ties"].config(text=str(summary["ties"]))
        turn_text = (
            "HAND COMPLETE" if finished else
            "AI THINKING" if searching else
            "YOUR TURN")
        turn_color = (
            COLORS["gold"] if finished else
            COLORS["cyan"] if searching else
            COLORS["emerald"])
        self.turn_label.config(text=turn_text, fg=turn_color)
        stage_name = {
            "preflop": "PRE-FLOP",
            "flop": "FLOP",
            "turn": "TURN",
            "river": "RIVER",
        }[state.round_name]
        self.stage_label.config(text=f"STAGE  ·  {stage_name}")
        amount_to_call = state.amount_to_call(state.human)
        legal = self.legal_actions(state.human.points, amount_to_call)
        for action, button in self.action_buttons.items():
            button.pack_forget()
            if action in legal:
                label = "Check" if action == "check" else action.title()
                if action == "call":
                    label = f"Call ${amount_to_call}"
                button.config(text=label)
                button.pack(side="left", padx=(0, 5), before=self.raise_spin)
        self.raise_spin.config(
            from_=GameScreen.MIN_RAISE,
            to=max(GameScreen.MIN_RAISE,
                   state.human.points - amount_to_call))
        if self.raise_amount.get() < GameScreen.MIN_RAISE:
            self.raise_amount.set(GameScreen.MIN_RAISE)
        for action, button in self.action_buttons.items():
            enabled = not finished and not searching and action in legal
            button.config(state="normal" if enabled else "disabled")
        self.raise_spin.config(
            state="normal" if not finished and not searching and "raise" in legal
            else "disabled")
        self.new_button.config(state="disabled" if searching else "normal")
        available = [action.upper() for action in ("check", "call", "raise", "fold")
                     if action in legal]
        if "call" in legal:
            available[available.index("CALL")] = f"CALL ${amount_to_call}"
        if finished:
            available = []
        elif searching:
            available = ["AI THINKING"]
        if self.available_actions_label is not None:
            self.available_actions_label.config(
                text="Available actions: " + (" · ".join(available) if available else "NONE"))
        if finished:
            next_step = "Hand complete. Start a new hand to play again."
        elif searching:
            next_step = "The AI is evaluating its response; the next stage begins when it acts."
        else:
            if amount_to_call:
                next_step = (
                    f"Choose CALL (${amount_to_call}), RAISE (at least "
                    f"${GameScreen.MIN_RAISE} more), or FOLD.")
            else:
                next_step = (
                    f"Choose CHECK, RAISE (at least ${GameScreen.MIN_RAISE}), "
                    "or FOLD.")
        if self.next_step_label is not None:
            self.next_step_label.config(text=next_step)
        if self.legal_hint_label is not None:
            unavailable = []
            if amount_to_call and "call" not in legal:
                unavailable.append(f"CALL needs ${amount_to_call}")
            if "raise" not in legal:
                unavailable.append(
                    f"RAISE needs ${amount_to_call + GameScreen.MIN_RAISE}")
            hint = "  ·  ".join(unavailable) if unavailable else (
                f"CHECK is free  ·  RAISE starts at ${GameScreen.MIN_RAISE}")
            self.legal_hint_label.config(text=hint)
        self.spinner_label.config(
            text=f"{spinner}  AI is evaluating available actions…" if searching else "")
        if searching:
            self.after(140, self._advance_spinner)

    MIN_RAISE = 20

    @staticmethod
    def legal_actions(points: int, amount_to_call: int = 0) -> set[str]:
        """Return actions the current chip stack can cover."""
        legal = {"fold"}
        if amount_to_call == 0:
            legal.add("check")
        elif points >= amount_to_call:
            legal.add("call")
        if points >= amount_to_call + GameScreen.MIN_RAISE:
            legal.add("raise")
        return legal

    def set_ai_result(self, result: SearchResult | None) -> None:
        if result is not None:
            if hasattr(self, "live_log"):
                action_line = (
                    f"Hand {result.action.upper()} | utility={result.utility:.3f} "
                    f"| nodes={result.nodes:,} | depth={result.depth} "
                    f"| time={result.decision_time_ms:.1f} ms"
                )
                self.live_log.insert("end", action_line + "\n")
                for action, utility in result.action_utilities.items():
                    self.live_log.insert("end", f"  {action.upper():<6} {utility:.3f}\n")
                self.live_log.see("end")

    def _advance_spinner(self) -> None:
        if not self.searching or not self.winfo_exists():
            return
        self.spinner_index = (self.spinner_index + 1) % len(self.spinner_frames)
        if self.table.state is not None:
            self.table.set_state(self.table.state, finished=self.finished,
                                 searching=True,
                                 spinner=self.spinner_frames[self.spinner_index])
        self.spinner_label.config(
            text=f"{self.spinner_frames[self.spinner_index]}  AI is evaluating available actions…")
        self.after(140, self._advance_spinner)


class DecisionTree(tk.Canvas):
    """Visualize measured utilities along the real MAX→CHANCE→MIN search."""

    def __init__(self, master, **kwargs) -> None:
        super().__init__(master, bg=COLORS["surface"], height=300,
                         highlightthickness=0, **kwargs)
        self.result: SearchResult | None = None
        self.details: tk.Label | None = None
        self.row_bounds: list[tuple[float, float, str]] = []
        self.bind("<Configure>", self._on_configure)
        self.bind("<Button-1>", self._on_click)

    def _on_configure(self, event) -> None:
        del event
        self.redraw()

    def set_details_widget(self, widget: tk.Label) -> None:
        self.details = widget

    def _on_click(self, event) -> None:
        if self.result is None:
            return
        for top, bottom, action in self.row_bounds:
            if top <= event.y <= bottom:
                utility = self.result.action_utilities.get(action)
                if self.details is not None and utility is not None:
                    selected = action == self.result.action
                    suffix = " This is the action selected by MAX." if selected else (
                        " MAX preferred another action.")
                    outcomes = [
                        float(item["probability"])
                        for item in self.result.trace
                        if item.get("kind") == "outcome"
                        and item.get("action") == action
                        and isinstance(item.get("probability"), (int, float))
                    ]
                    probability_total = sum(outcomes)
                    self.details.config(
                        text=f"{action.upper()} expected utility: {utility:.3f} · "
                             f"{len(outcomes)} chance outcomes · probability total "
                             f"{probability_total:.3f}.{suffix}")
                return

    def set_result(self, result: SearchResult | None) -> None:
        self.result = result
        self.redraw()

    def redraw(self) -> None:
        self.delete("all")
        width = max(self.winfo_width(), 760)
        height = max(self.winfo_height(), 300)
        if self.result is None:
            self.create_text(width / 2, height / 2,
                             text="Run an AI decision to reveal its measured search tree.",
                             fill=COLORS["muted"], font=(FONT, 10))
            return

        root_x = 74
        action_x = width * .27
        chance_x = width * .58
        min_x = width * .82
        y_values = [height * (0.20 + index * 0.20) for index in range(4)]
        self.row_bounds = []
        self._node(root_x, height / 2, "MAX", COLORS["emerald"], "decision")
        utilities = self.result.action_utilities
        chance_by_action: dict[str, float] = {}
        min_values: dict[str, list[float]] = {}
        outcome_probabilities: dict[str, list[float]] = {}
        for event in self.result.trace:
            if event.get("kind") == "utility" and event.get("node_type") == "CHANCE":
                action = str(event.get("action", ""))
                utility = event.get("utility")
                if action and isinstance(utility, (int, float)):
                    chance_by_action[action] = float(utility)
            if event.get("kind") == "outcome" and event.get("node_type") == "CHANCE":
                action = str(event.get("action", ""))
                probability = event.get("probability")
                if action and isinstance(probability, (int, float)):
                    outcome_probabilities.setdefault(action, []).append(float(probability))
            if event.get("kind") == "utility" and event.get("node_type") == "MIN":
                action = str(event.get("action", ""))
                utility = event.get("utility")
                if action and isinstance(utility, (int, float)):
                    min_values.setdefault(action, []).append(float(utility))

        selected = self.result.action
        colors = {"fold": COLORS["red"], "check": COLORS["emerald"],
                  "call": COLORS["cyan"], "raise": COLORS["gold"]}
        for action, y in zip(("fold", "check", "call", "raise"), y_values):
            self.row_bounds.append((y - 30, y + 30, action))
            action_color = colors[action]
            chance_value = chance_by_action.get(action)
            probabilities = outcome_probabilities.get(action, [])
            probability_label = (
                f"n={len(probabilities)} · p={probabilities[0]:.3f}"
                if probabilities else "no samples")
            outcomes = min_values.get(action, [])
            min_value = sum(outcomes) / len(outcomes) if outcomes else None
            self.create_line(root_x + 45, height / 2, action_x - 54, y,
                             fill=action_color if action == selected else COLORS["border"],
                             width=3 if action == selected else 1)
            self.create_line(action_x + 52, y, chance_x - 46, y,
                             fill=COLORS["border"], width=2)
            self.create_line(chance_x + 48, y, min_x - 42, y,
                             fill=COLORS["border"], width=2)
            self._node(action_x, y, action.upper(), action_color, "action")
            self._node(chance_x, y, "CHANCE", COLORS["cyan"],
                       f"E[U] {chance_value:.3f}" if chance_value is not None else "E[U] —")
            self.create_text((chance_x + min_x) / 2, y - 11,
                             text=f"each p={probabilities[0]:.3f}" if probabilities else "p —",
                             fill=COLORS["cyan"], font=(MONO_FONT, 7))
            self._node(min_x, y, "MIN",
                       COLORS["red"],
                       f"E[min] {min_value:.3f}" if min_value is not None else "E[min] —")
            self.create_text(chance_x, y + 34, text=probability_label,
                             fill=COLORS["muted"], font=(MONO_FONT, 7))
            utility = utilities.get(action)
            if utility is not None:
                self.create_text(min_x + 48, y, text=f"U {utility:.3f}",
                                 anchor="w", fill=COLORS["gold"] if action == selected
                                 else COLORS["muted"], font=(MONO_FONT, 8, "bold"))
        for x, label in ((root_x, "MAX ACTION"), (action_x, "CANDIDATE"),
                         (chance_x, "EXPECTED VALUE"), (min_x, "ADVERSARIAL")):
            self.create_text(x, 20, text=label, fill=COLORS["subtle"],
                             font=(FONT, 7, "bold"))

    def _node(self, x: float, y: float, title: str, color: str,
              subtitle: str) -> None:
        width = 90 if title in ("CHANCE", "MAX") else 82
        rounded_polygon(self, x - width / 2, y - 20, x + width / 2, y + 20,
                        8, fill="#182431", outline=color, width=2)
        self.create_text(x, y - 4, text=title, fill=color,
                         font=(FONT, 8, "bold"))
        self.create_text(x, y + 9, text=subtitle, fill=COLORS["muted"],
                         font=(MONO_FONT, 7))


class AIAnalysisScreen(Page):
    def __init__(self, master) -> None:
        super().__init__(master)
        self.result: SearchResult | None = None
        self._build()

    def _build(self) -> None:
        header = tk.Frame(self, bg=COLORS["background"])
        header.pack(fill="x", pady=(0, 12))
        tk.Label(header, text="DECISION INTELLIGENCE",
                 bg=COLORS["background"], fg=COLORS["cyan"],
                 font=(FONT, 8, "bold")).pack(anchor="w")
        tk.Label(header, text="AI Analysis", bg=COLORS["background"],
                 fg=COLORS["text"], font=(FONT, 22, "bold")).pack(anchor="w")
        self.current_decision = tk.Label(
            header, text="Waiting for AI decision.", bg=COLORS["background"],
            fg=COLORS["gold"], font=(FONT, 12, "bold"))
        self.current_decision.pack(anchor="e", side="right", pady=(0, 8))

        metrics = tk.Frame(self, bg=COLORS["background"])
        metrics.pack(fill="x", pady=(0, 12))
        self.metric_cards: dict[str, MetricCard] = {}
        for index, (key, title, hint, color) in enumerate((
            ("utility", "Expected utility", "algorithm output", COLORS["gold"]),
            ("depth", "Search depth", "configured depth", COLORS["emerald"]),
            ("nodes", "Search nodes", "MAX / MIN / CHANCE", COLORS["cyan"]),
            ("outcomes", "Chance outcomes", "sampled states", COLORS["purple"]),
            ("time", "Decision time", "measured milliseconds", COLORS["text"]),
        )):
            card = MetricCard(metrics, title, "—", color, hint)
            card.grid(row=0, column=index, sticky="nsew",
                      padx=(0 if index == 0 else 6, 0 if index == 4 else 6))
            metrics.columnconfigure(index, weight=1, uniform="analysis_metric")
            self.metric_cards[key] = card

        tree_panel = Panel(self, padding=13)
        tree_panel.pack(fill="both", expand=True, pady=(0, 12))
        row = tk.Frame(tree_panel.content, bg=COLORS["surface"])
        row.pack(fill="x", pady=(0, 8))
        tk.Label(row, text="SEARCH TREE", bg=COLORS["surface"],
                 fg=COLORS["text"], font=(FONT, 10, "bold")).pack(side="left")
        self.node_count_label = tk.Label(row, text="MAX 0   MIN 0   CHANCE 0",
                                         bg=COLORS["surface"], fg=COLORS["muted"],
                                         font=(MONO_FONT, 8))
        self.node_count_label.pack(side="right")
        self.tree = DecisionTree(tree_panel.content)
        self.tree.pack(fill="both", expand=True)
        self.tree_details = tk.Label(
            tree_panel.content,
            text="Select an action row to inspect its measured expected utility.",
            bg=COLORS["surface"], fg=COLORS["muted"],
            font=(FONT, 8), anchor="w")
        self.tree_details.pack(fill="x", pady=(5, 0))
        self.tree.set_details_widget(self.tree_details)
        Tooltip(self.node_count_label,
                "Counts are collected from actual search visits and sampled chance outcomes.")

        log_panel = Panel(self, padding=12)
        log_panel.pack(fill="both", expand=True)
        tk.Label(log_panel.content, text="LIVE SEARCH TRACE",
                 bg=COLORS["surface"], fg=COLORS["text"],
                 font=(FONT, 9, "bold")).pack(anchor="w", pady=(0, 8))
        self.log = ScrollableText(log_panel.content, height=8)
        self.log.pack(fill="both", expand=True)

    def append_event(self, event: dict[str, object]) -> None:
        kind = str(event.get("kind", ""))
        node_type = str(event.get("node_type", "MUTED"))
        message = event.get("message")
        if kind == "node":
            action = event.get("action")
            detail = f"{node_type} node visited"
            if action:
                detail += f" for {str(action).upper()}"
            detail += f" at depth {event.get('depth', 0)}"
            self.log.append(detail, node_type)
        elif kind == "outcome":
            self.log.append(str(message or "Chance outcome evaluated."), "CHANCE")
        elif kind == "action":
            self.log.append(str(message or "Action utility calculated."), "MAX")
        elif kind == "decision":
            self.log.append(str(message or "AI decision selected."), "DECISION")
        elif kind == "status":
            self.log.append(str(message or "Search started."), "MUTED")

    def set_result(self, result: SearchResult | None) -> None:
        self.result = result
        self.tree.set_result(result)
        if result is None:
            self.current_decision.config(text="Waiting for AI decision.")
            for card in self.metric_cards.values():
                card.set_value("—")
            self.node_count_label.config(text="MAX 0   MIN 0   CHANCE 0")
            return
        self.current_decision.config(text=f"SELECTED  /  {result.action.upper()}")
        values = {
            "utility": f"{result.utility:.3f}",
            "depth": str(result.depth),
            "nodes": f"{result.nodes:,}",
            "outcomes": f"{result.simulations:,}",
            "time": f"{result.decision_time_ms:.1f} ms",
        }
        for key, value in values.items():
            self.metric_cards[key].set_value(value)
        counts = result.node_counts
        self.node_count_label.config(
            text=f"MAX {counts.get('MAX', 0):,}   MIN {counts.get('MIN', 0):,}   "
                 f"CHANCE {counts.get('CHANCE', 0):,}")


class ChartPanel(Panel):
    """A self-contained Canvas chart with measured-only data and empty states."""

    def __init__(self, master, title: str, subtitle: str, *, height: int = 205) -> None:
        super().__init__(master, padding=12)
        tk.Label(self.content, text=title, bg=COLORS["surface"],
                 fg=COLORS["text"], font=(FONT, 10, "bold")).pack(anchor="w")
        tk.Label(self.content, text=subtitle, bg=COLORS["surface"],
                 fg=COLORS["muted"], font=(FONT, 8)).pack(anchor="w", pady=(3, 7))
        self.canvas = tk.Canvas(self.content, height=height, bg=COLORS["surface"],
                                highlightthickness=0)
        self.canvas.pack(fill="both", expand=True)

    def draw_line(self, values: list[float], color: str, formatter=str) -> None:
        canvas = self.canvas
        canvas.delete("all")
        width = max(220, canvas.winfo_width())
        height = max(140, canvas.winfo_height())
        if not values:
            canvas.create_text(width / 2, height / 2,
                              text="Complete a few AI decisions to populate this chart.",
                              fill=COLORS["subtle"], font=(FONT, 9), width=width - 30)
            return
        low, high = min(values), max(values)
        if high == low:
            high += 1
            low = max(0, low - 1)
        left, right, top, bottom = 38, width - 12, 12, height - 27
        self._grid(canvas, left, right, top, bottom)
        points = []
        for index, value in enumerate(values):
            x = left + (right - left) * index / max(1, len(values) - 1)
            y = bottom - (value - low) / (high - low) * (bottom - top)
            points.extend((x, y))
        if len(points) >= 4:
            canvas.create_line(*points, fill=color, width=2, smooth=True)
        for index in range(0, len(points), 2):
            canvas.create_oval(points[index] - 3, points[index + 1] - 3,
                               points[index] + 3, points[index + 1] + 3,
                               fill=color, outline=COLORS["surface"])
        canvas.create_text(left, top - 1, text=formatter(high), anchor="sw",
                           fill=COLORS["muted"], font=(MONO_FONT, 7))

    def draw_bars(self, entries: list[tuple[str, float, str]],
                  formatter=str) -> None:
        canvas = self.canvas
        canvas.delete("all")
        width = max(220, canvas.winfo_width())
        height = max(140, canvas.winfo_height())
        if not entries:
            canvas.create_text(width / 2, height / 2,
                              text="No measured values yet. Play a hand to collect data.",
                              fill=COLORS["subtle"], font=(FONT, 9), width=width - 30)
            return
        left, right, top, bottom = 12, width - 12, 12, height - 34
        self._grid(canvas, left, right, top, bottom)
        maximum = max((value for _, value, _ in entries), default=1) or 1
        group_width = (right - left) / len(entries)
        for index, (label, value, color) in enumerate(entries):
            bar_width = min(42, group_width * .46)
            bar_height = (bottom - top) * value / maximum
            x = left + group_width * (index + .5)
            canvas.create_rectangle(x - bar_width / 2, bottom - bar_height,
                                    x + bar_width / 2, bottom,
                                    fill=color, outline="")
            canvas.create_text(x, bottom - bar_height - 10, text=formatter(value),
                               fill=COLORS["text"], font=(MONO_FONT, 7))
            canvas.create_text(x, bottom + 15, text=label, fill=COLORS["muted"],
                               font=(FONT, 8))

    @staticmethod
    def _grid(canvas: tk.Canvas, left: int, right: int, top: int, bottom: int) -> None:
        for step in range(4):
            y = top + (bottom - top) * step / 3
            canvas.create_line(left, y, right, y,
                               fill=COLORS["border"], dash=(2, 5))


class StatisticsScreen(Page):
    def __init__(self, master, stats: PerformanceStats, on_back) -> None:
        super().__init__(master)
        self.stats = stats
        self.on_back = on_back
        self._build()

    def _build(self) -> None:
        header = tk.Frame(self, bg=COLORS["background"])
        header.pack(fill="x", pady=(0, 12))
        self.back_button = ttk.Button(
            header, text="← Back to Game", command=self.on_back,
            style="Primary.TButton")
        self.back_button.pack(side="right", pady=(8, 0))
        tk.Label(header, text="SESSION METRICS", bg=COLORS["background"],
                 fg=COLORS["emerald"], font=(FONT, 8, "bold")).pack(anchor="w")
        tk.Label(header, text="Statistics", bg=COLORS["background"],
                 fg=COLORS["text"], font=(FONT, 22, "bold")).pack(anchor="w")
        metrics = tk.Frame(self, bg=COLORS["background"])
        metrics.pack(fill="x", pady=(0, 12))
        self.cards: dict[str, MetricCard] = {}
        for index, (key, title, accent) in enumerate((
            ("games_played", "Games played", COLORS["text"]),
            ("human_wins", "Human wins", COLORS["cyan"]),
            ("ai_wins", "AI wins", COLORS["emerald"]),
            ("ties", "Draws", COLORS["gold"]),
            ("ai_win_percentage", "AI win rate", COLORS["purple"]),
            ("average_decision_ms", "Avg decision time", COLORS["text"]),
        )):
            card = MetricCard(metrics, title, "0", accent)
            card.grid(row=index // 3, column=index % 3, sticky="nsew",
                      padx=5, pady=5)
            metrics.columnconfigure(index % 3, weight=1, uniform="stat_card")
            self.cards[key] = card
        for row in range(2):
            metrics.rowconfigure(row, weight=1)

        charts = tk.Frame(self, bg=COLORS["background"])
        charts.pack(fill="both", expand=True)
        for column in range(2):
            charts.columnconfigure(column, weight=1, uniform="chart")
        for row in range(2):
            charts.rowconfigure(row, weight=1, uniform="chart_row")
        self.utility_chart = ChartPanel(
            charts, "AI utility over time", "Expected utility recorded per AI decision")
        self.utility_chart.grid(row=0, column=0, sticky="nsew", padx=(0, 6), pady=6)
        self.time_chart = ChartPanel(
            charts, "Decision time by difficulty", "Average measured milliseconds")
        self.time_chart.grid(row=0, column=1, sticky="nsew", padx=(6, 0), pady=6)
        self.depth_chart = ChartPanel(
            charts, "Search profile comparison", "Average observed depth and sampled outcomes")
        self.depth_chart.grid(row=1, column=0, sticky="nsew", padx=(0, 6), pady=6)
        self.outcome_chart = ChartPanel(
            charts, "Game outcomes", "Completed hands in this session")
        self.outcome_chart.grid(row=1, column=1, sticky="nsew", padx=(6, 0), pady=6)

    def refresh(self) -> None:
        summary = self.stats.summary()
        for key, card in self.cards.items():
            value = summary[key]
            suffix = "%" if key == "ai_win_percentage" else (
                " ms" if key == "average_decision_ms" else "")
            card.set_value(f"{value}{suffix}")

        utility_values = [
            float(record["utility"]) for record in self.stats.decision_history
            if isinstance(record.get("utility"), (int, float))
        ]
        self.utility_chart.draw_line(utility_values, COLORS["emerald"],
                                     lambda value: f"{value:.2f}")

        difficulties = ("Easy", "Medium", "Hard")
        time_entries = []
        depth_entries = []
        for name, color in zip(difficulties,
                               (COLORS["emerald"], COLORS["cyan"], COLORS["gold"])):
            decisions = [record for record in self.stats.decision_history
                         if record["difficulty"] == name]
            if decisions:
                avg_time = sum(float(item["time_ms"]) for item in decisions) / len(decisions)
                avg_depth = sum(float(item["depth"]) for item in decisions) / len(decisions)
                avg_simulations = sum(float(item["simulations"]) for item in decisions) / len(decisions)
                time_entries.append((name, avg_time, color))
                depth_entries.append((name, avg_depth, color))
                depth_entries.append((f"{name[0]} sim", avg_simulations, COLORS["purple"]))
        self.time_chart.draw_bars(time_entries, lambda value: f"{value:.0f}")
        self.depth_chart.draw_bars(depth_entries, lambda value: f"{value:.0f}")
        outcome_entries = [
            ("Human", float(self.stats.human_wins), COLORS["cyan"]),
            ("AI", float(self.stats.ai_wins), COLORS["emerald"]),
            ("Draw", float(self.stats.ties), COLORS["gold"]),
        ]
        if not any(value for _, value, _ in outcome_entries):
            outcome_entries = []
        self.outcome_chart.draw_bars(outcome_entries, lambda value: str(int(value)))


class HistoryScreen(Page):
    def __init__(self, master, history, on_export) -> None:
        super().__init__(master)
        self.history = history
        self.on_export = on_export
        self._build()

    def _build(self) -> None:
        header = tk.Frame(self, bg=COLORS["background"])
        header.pack(fill="x", pady=(0, 12))
        tk.Label(header, text="SESSION ARCHIVE", bg=COLORS["background"],
                 fg=COLORS["gold"], font=(FONT, 8, "bold")).pack(anchor="w")
        title_row = tk.Frame(header, bg=COLORS["background"])
        title_row.pack(fill="x")
        tk.Label(title_row, text="Game History", bg=COLORS["background"],
                 fg=COLORS["text"], font=(FONT, 22, "bold")).pack(side="left")
        controls = tk.Frame(title_row, bg=COLORS["background"])
        controls.pack(side="right")
        HoverButton(controls, "Export CSV", lambda: self.on_export("csv")).pack(
            side="left", padx=4)
        HoverButton(controls, "Export JSON", lambda: self.on_export("json")).pack(
            side="left", padx=4)
        panel = Panel(self, padding=10)
        panel.pack(fill="both", expand=True)
        self.list = ScrollableText(panel.content, height=20)
        self.list.pack(fill="both", expand=True)

    def refresh(self) -> None:
        self.list.clear()
        records = self.history.records
        if not records:
            self.list.append("No games recorded yet.", "MUTED")
            self.list.append("Play a hand to create your first session history entry.")
            return
        for record in records:
            pieces = [f"{key}={value}" for key, value in record.items()]
            self.list.append("  ·  ".join(pieces), "MUTED")


class AboutScreen(Page):
    def __init__(self, master) -> None:
        super().__init__(master)
        self._build()

    def _build(self) -> None:
        header = tk.Frame(self, bg=COLORS["background"])
        header.pack(fill="x", pady=(0, 12))
        tk.Label(header, text="PROJECT GUIDE", bg=COLORS["background"],
                 fg=COLORS["purple"], font=(FONT, 8, "bold")).pack(anchor="w")
        tk.Label(header, text="About the project", bg=COLORS["background"],
                 fg=COLORS["text"], font=(FONT, 22, "bold")).pack(anchor="w")

        sections = [
            ("What is Expectiminimax?",
             "Expectiminimax extends Minimax to environments with uncertainty. "
             "MAX chooses the action with the greatest utility, MIN models a "
             "least-favorable opponent response, and CHANCE averages possible "
             "random outcomes using their probabilities."),
            ("How this simulator applies it",
             "For each available AI action, the search evaluates sampled future "
             "community-card outcomes. Each outcome is weighted by its sampling "
             "probability and combined with an adversarial response estimate. "
             "The selected action is the one with the highest measured expected utility."),
            ("Search terms",
             "MAX node — AI decision point.  MIN node — adversarial response.  "
             "CHANCE node — probability-weighted future card outcomes.  "
             "Expected utility — the average score of possible outcomes, weighted "
             "by their probabilities."),
            ("Difficulty and transparency",
             "Easy, Medium, and Hard alter the actual search depth and the number "
             "of chance samples. The AI Analysis page displays values returned by "
             "the search, including utility, node counts, sample count, and elapsed time."),
            ("Responsible use",
             "This is a non-wagering educational simulator. Points are virtual "
             "counters only. There are no deposits, cash conversion, payouts, or "
             "gambling-service integrations."),
        ]
        for title, body in sections:
            panel = Panel(self, padding=18)
            panel.pack(fill="x", pady=(0, 10))
            tk.Label(panel.content, text=title, bg=COLORS["surface"],
                     fg=COLORS["text"], font=(FONT, 12, "bold")).pack(anchor="w")
            tk.Label(panel.content, text=body, bg=COLORS["surface"],
                     fg=COLORS["muted"], font=(FONT, 10), justify="left",
                     wraplength=850).pack(anchor="w", pady=(7, 0))


class HowToPlayScreen(Page):
    """Beginner guide to the game flow and algorithm metrics."""

    def __init__(self, master) -> None:
        super().__init__(master)
        self._build()

    def _build(self) -> None:
        header = tk.Frame(self, bg=COLORS["background"])
        header.pack(fill="x", pady=(0, 12))
        tk.Label(header, text="QUICK START", bg=COLORS["background"],
                 fg=COLORS["emerald"], font=(FONT, 8, "bold")).pack(anchor="w")
        tk.Label(header, text="How to Play", bg=COLORS["background"],
                 fg=COLORS["text"], font=(FONT, 22, "bold")).pack(anchor="w")

        instructions = (
            ("01  Start a hand",
             "Open Play Game and choose New Hand. If a hand is still underway, "
             "the simulator asks you to confirm before replacing it."),
            ("02  Read your cards",
             "Your two private cards are shown face-up at the bottom of the table. "
             "The AI's hole cards stay face-down until a showdown. Community cards "
             "are shared by both players. Each player's final hand is made from "
             "their two private cards plus the shared community cards."),
            ("03  Follow the stages",
             "PRE-FLOP starts with each player holding two private cards and no "
             "community cards. FLOP reveals three shared cards. TURN reveals the "
             "fourth shared card, and RIVER reveals the fifth. In each stage, you "
             "act first and the AI responds; after the AI acts, the game advances "
             "to the next stage unless the hand ends."),
            ("04  Choose an action",
             "CHECK continues without spending virtual points. CALL subtracts one "
             "virtual point and adds one point to the pot. RAISE subtracts three "
             "virtual points and adds three points to the pot. FOLD ends the hand; "
             "the other player wins the current pot. CHECK and FOLD are always "
             "available during an active hand; CALL requires at least one point "
             "and RAISE requires at least three. Unaffordable actions are disabled."),
            ("05  Determine the winner",
             "If a player folds, the other player wins the virtual pot immediately. "
             "Otherwise, after the AI acts on the RIVER, the best five-card poker "
             "hand from each player's two private cards and the five shared community "
             "cards is compared. The higher evaluated hand wins the pot; equal hands "
             "split it, with any odd point going to the AI. The evaluator handles all "
             "ten ranks and their tie breakers."),
            ("06  Understand the AI",
             "MAX compares candidate actions. CHANCE samples unseen future community "
             "cards and weights each sampled outcome by its probability. MIN evaluates "
             "an adversarial response. The highest expected utility becomes the AI action."),
            ("07  Read AI metrics",
             "Expected utility is the search's score for the selected action. Search "
             "depth is the configured depth; nodes count visited search states; chance "
             "outcomes count sampled outcomes; decision time is the measured search "
             "duration. The AI Analysis page shows the decision trace and tree."),
        )
        for title, body in instructions:
            panel = Panel(self, padding=15)
            panel.pack(fill="x", pady=(0, 8))
            tk.Label(panel.content, text=title, bg=COLORS["surface"],
                     fg=COLORS["text"], font=(FONT, 10, "bold")).pack(anchor="w")
            tk.Label(panel.content, text=body, bg=COLORS["surface"],
                     fg=COLORS["muted"], font=(FONT, 9), justify="left",
                     wraplength=860).pack(anchor="w", pady=(5, 0))


__all__ = [
    "AboutScreen", "AIAnalysisScreen", "GameScreen", "HistoryScreen",
    "HomeScreen", "HowToPlayScreen", "StatisticsScreen",
]
