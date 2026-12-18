"""Shared colors, spacing, and ttk styles for the simulator UI."""

from tkinter import ttk


COLORS = {
    "background": "#080D14",
    "surface": "#121A24",
    "surface_alt": "#172230",
    "surface_hover": "#1D2A39",
    "table": "#064E3B",
    "table_light": "#0A654A",
    "emerald": "#10B981",
    "cyan": "#22D3EE",
    "gold": "#F5C451",
    "text": "#F4F7FA",
    "muted": "#9BA9B8",
    "subtle": "#687789",
    "border": "#243242",
    "red": "#F87171",
    "purple": "#A78BFA",
    "white": "#FFFFFF",
}

FONT = "Segoe UI"
MONO_FONT = "Cascadia Mono"


def configure_styles(root) -> None:
    """Set a consistent dark theme for native ttk widgets."""
    style = ttk.Style(root)
    style.theme_use("clam")
    style.configure(".", font=(FONT, 10), background=COLORS["background"],
                    foreground=COLORS["text"])
    style.configure("TFrame", background=COLORS["background"])
    style.configure("Surface.TFrame", background=COLORS["surface"])
    style.configure("TLabel", background=COLORS["background"],
                    foreground=COLORS["text"])
    style.configure("Muted.TLabel", background=COLORS["background"],
                    foreground=COLORS["muted"])
    style.configure("Surface.TLabel", background=COLORS["surface"],
                    foreground=COLORS["text"])
    style.configure("Title.TLabel", font=(FONT, 22, "bold"),
                    foreground=COLORS["text"])
    style.configure("Heading.TLabel", font=(FONT, 13, "bold"),
                    foreground=COLORS["text"])
    style.configure("Eyebrow.TLabel", font=(FONT, 9, "bold"),
                    foreground=COLORS["emerald"])
    style.configure("Metric.TLabel", font=(FONT, 21, "bold"),
                    foreground=COLORS["text"])
    style.configure("TButton", padding=(12, 9), relief="flat",
                    background=COLORS["surface_alt"],
                    foreground=COLORS["text"])
    style.map("TButton",
              background=[("active", COLORS["surface_hover"]),
                          ("disabled", COLORS["surface"])],
              foreground=[("disabled", COLORS["subtle"])])
    style.configure("Primary.TButton", padding=(14, 10), relief="flat",
                    background=COLORS["emerald"], foreground="#04110D",
                    font=(FONT, 10, "bold"))
    style.map("Primary.TButton",
              background=[("active", "#34D399"), ("disabled", COLORS["surface"])])
    style.configure("Nav.TButton", anchor="w", padding=(13, 11),
                    background=COLORS["background"], foreground=COLORS["muted"])
    style.map("Nav.TButton",
              background=[("active", COLORS["surface_alt"])],
              foreground=[("active", COLORS["text"])])
    style.configure("SelectedNav.TButton", anchor="w", padding=(13, 11),
                    background="#12372F", foreground=COLORS["emerald"],
                    font=(FONT, 10, "bold"))
    style.configure("TScrollbar", background=COLORS["surface_alt"],
                    troughcolor=COLORS["surface"], bordercolor=COLORS["surface"],
                    arrowcolor=COLORS["muted"])
