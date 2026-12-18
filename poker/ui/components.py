"""Reusable visual components built only from Tkinter and ttk."""

import tkinter as tk
from tkinter import ttk
from typing import Callable

from ..cards import Card, Suit
from .theme import COLORS, FONT, MONO_FONT


def rounded_polygon(canvas: tk.Canvas, x1: float, y1: float, x2: float,
                    y2: float, radius: float, **kwargs) -> int:
    """Draw a rounded rectangle as a smoothed Tk Canvas polygon."""
    radius = min(radius, (x2 - x1) / 2, (y2 - y1) / 2)
    points = [
        x1 + radius, y1, x2 - radius, y1, x2, y1,
        x2, y1 + radius, x2, y2 - radius, x2, y2,
        x2 - radius, y2, x1 + radius, y2, x1, y2,
        x1, y2 - radius, x1, y1 + radius, x1, y1,
    ]
    return canvas.create_polygon(points, smooth=True, splinesteps=12, **kwargs)


class Panel(tk.Frame):
    """A subtly outlined dark panel with consistent padding."""

    def __init__(self, master, *, padding: int = 16, **kwargs) -> None:
        super().__init__(master, bg=COLORS["surface"], highlightthickness=1,
                         highlightbackground=COLORS["border"], **kwargs)
        self.content = tk.Frame(self, bg=COLORS["surface"])
        self.content.pack(fill="both", expand=True, padx=padding, pady=padding)


class MetricCard(Panel):
    """A compact value-and-label card for live game statistics."""

    def __init__(self, master, label: str, value: str = "—",
                 accent: str | None = None, hint: str = "") -> None:
        super().__init__(master, padding=13)
        self.label = tk.Label(self.content, text=label.upper(), bg=COLORS["surface"],
                              fg=COLORS["muted"], font=(FONT, 8, "bold"))
        self.label.pack(anchor="w")
        self.value_label = tk.Label(self.content, text=value, bg=COLORS["surface"],
                                    fg=accent or COLORS["text"],
                                    font=(FONT, 20, "bold"))
        self.value_label.pack(anchor="w", pady=(5, 0))
        if hint:
            tk.Label(self.content, text=hint, bg=COLORS["surface"],
                     fg=COLORS["subtle"], font=(FONT, 8)).pack(anchor="w", pady=(3, 0))

    def set_value(self, value: str) -> None:
        self.value_label.config(text=value)


class PlayingCard(tk.Canvas):
    """A real card face or face-down card back drawn at any requested size."""

    def __init__(self, master, width: int = 72, height: int = 102,
                 hover: bool = True, **kwargs) -> None:
        super().__init__(master, width=width, height=height, bg=COLORS["surface"],
                         highlightthickness=0, bd=0, **kwargs)
        self.card: Card | None = None
        self.face_down = False
        self.card_width = width
        self.card_height = height
        self.hover = hover
        if hover:
            self.bind("<Enter>", self._on_enter)
            self.bind("<Leave>", self._on_leave)

    def show(self, card: Card | None = None, *, face_down: bool = False) -> None:
        self.card = card
        self.face_down = face_down
        self._draw()

    def _draw(self) -> None:
        self.delete("all")
        width, height = self.card_width, self.card_height
        outline = COLORS["gold"] if self.hover and getattr(self, "_hovered", False) else "#D7DEE5"
        rounded_polygon(self, 3, 4, width - 3, height - 3, 9,
                        fill="#000000", outline="")
        rounded_polygon(self, 1, 1, width - 5, height - 7, 9,
                        fill="#FFFFFF", outline=outline, width=2)
        if self.face_down:
            rounded_polygon(self, 7, 7, width - 11, height - 13, 7,
                            fill="#123E37", outline="#10B981", width=1)
            for offset in range(10, int(width - 13), 9):
                self.create_line(offset, 10, offset, height - 17,
                                 fill="#1B6656", width=1)
            self.create_text(width / 2 - 2, height / 2 - 1, text="♠",
                             fill="#49D6A0", font=(FONT, 23, "bold"))
            return
        if self.card is None:
            self.create_text(width / 2 - 2, height / 2, text="",
                             fill=COLORS["muted"])
            return
        suit = self.card.suit
        color = "#C2414B" if suit in (Suit.DIAMONDS, Suit.HEARTS) else "#17212A"
        rank_text = {11: "J", 12: "Q", 13: "K", 14: "A"}.get(
            self.card.rank, str(self.card.rank))
        symbol = suit.value
        self.create_text(11, 12, text=rank_text, anchor="nw", fill=color,
                         font=(FONT, 12, "bold"))
        self.create_text(11, 29, text=symbol, anchor="nw", fill=color,
                         font=(FONT, 11, "bold"))
        self.create_text(width / 2 - 2, height / 2 + 3, text=symbol,
                         fill=color, font=(FONT, 27, "bold"))
        self.create_text(width - 12, height - 13, text=rank_text, anchor="se",
                         fill=color, font=(FONT, 12, "bold"))

    def _on_enter(self, _event) -> None:
        del _event
        self._hovered = True
        self._draw()

    def _on_leave(self, _event) -> None:
        del _event
        self._hovered = False
        self._draw()


class Tooltip:
    """Small help tooltip for AI terminology and game controls."""

    def __init__(self, widget, text: str) -> None:
        self.widget = widget
        self.text = text
        self.window: tk.Toplevel | None = None
        widget.bind("<Enter>", self._show)
        widget.bind("<Leave>", self._hide)

    def _show(self, _event=None) -> None:
        del _event
        if self.window is not None:
            return
        x = self.widget.winfo_rootx() + 14
        y = self.widget.winfo_rooty() + self.widget.winfo_height() + 5
        self.window = tk.Toplevel(self.widget)
        self.window.wm_overrideredirect(True)
        self.window.wm_geometry(f"+{x}+{y}")
        tk.Label(self.window, text=self.text, justify="left",
                 bg=COLORS["surface_alt"], fg=COLORS["text"],
                 font=(FONT, 9), padx=10, pady=7,
                 wraplength=280).pack()

    def _hide(self, _event=None) -> None:
        del _event
        if self.window is not None:
            self.window.destroy()
            self.window = None


class ScrollableText(tk.Frame):
    """A dark monospaced text view with a themed vertical scrollbar."""

    def __init__(self, master, *, height: int = 12, **kwargs) -> None:
        super().__init__(master, bg=COLORS["surface"], **kwargs)
        self.text = tk.Text(self, height=height, wrap="word",
                            bg=COLORS["surface"], fg=COLORS["text"],
                            insertbackground=COLORS["text"], relief="flat",
                            borderwidth=0, padx=10, pady=9,
                            font=(MONO_FONT, 9), spacing1=2, spacing3=3)
        scrollbar = ttk.Scrollbar(self, orient="vertical", command=self.text.yview)
        self.text.configure(yscrollcommand=scrollbar.set)
        self.text.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")
        self.text.tag_configure("MAX", foreground=COLORS["emerald"])
        self.text.tag_configure("MIN", foreground=COLORS["red"])
        self.text.tag_configure("CHANCE", foreground=COLORS["cyan"])
        self.text.tag_configure("DECISION", foreground=COLORS["gold"])
        self.text.tag_configure("MUTED", foreground=COLORS["muted"])

    def append(self, message: str, tag: str = "MUTED") -> None:
        self.text.insert("end", message + "\n", tag)
        self.text.see("end")

    def clear(self) -> None:
        self.text.delete("1.0", "end")


class HoverButton(ttk.Button):
    """A consistently styled ttk button; active hover is provided by ttk styles."""

    def __init__(self, master, text: str, command: Callable[[], None],
                 *, primary: bool = False, **kwargs) -> None:
        super().__init__(master, text=text, command=command,
                         style="Primary.TButton" if primary else "TButton", **kwargs)
