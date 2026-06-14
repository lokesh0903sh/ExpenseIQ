"""
Matplotlib dark theme configuration for analytics charts.

Matches the ExpenseIQ color palette for consistent chart styling.
"""

from matplotlib.figure import Figure
from matplotlib.axes import Axes

from app.utils.constants import Colors

# Hex colors without # for matplotlib
CHART_COLORS = {
    "background": Colors.BACKGROUND,
    "card": Colors.CARD,
    "text": Colors.TEXT,
    "text_muted": Colors.TEXT_MUTED,
    "primary": Colors.PRIMARY,
    "success": Colors.SUCCESS,
    "danger": Colors.DANGER,
    "warning": Colors.WARNING,
    "border": Colors.BORDER,
}

# Palette for pie chart segments
PIE_PALETTE = [
    Colors.PRIMARY,
    Colors.SUCCESS,
    Colors.WARNING,
    Colors.DANGER,
    "#8B5CF6",
    "#EC4899",
    "#14B8A6",
    "#F97316",
    "#6366F1",
    "#84CC16",
]


def apply_dark_theme(figure: Figure, axes: Axes) -> None:
    """Apply ExpenseIQ dark theme to a matplotlib figure and axes."""
    figure.patch.set_facecolor(CHART_COLORS["background"])
    axes.set_facecolor(CHART_COLORS["card"])
    axes.tick_params(colors=CHART_COLORS["text_muted"], labelsize=9)
    axes.xaxis.label.set_color(CHART_COLORS["text_muted"])
    axes.yaxis.label.set_color(CHART_COLORS["text_muted"])
    axes.title.set_color(CHART_COLORS["text"])
    for spine in axes.spines.values():
        spine.set_color(CHART_COLORS["border"])


def create_figure(figsize=(5.5, 4.0)) -> tuple[Figure, Axes]:
    """Create a themed figure and axes pair."""
    figure = Figure(figsize=figsize, dpi=100)
    axes = figure.add_subplot(111)
    apply_dark_theme(figure, axes)
    return figure, axes
