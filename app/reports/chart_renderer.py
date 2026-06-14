"""
Matplotlib chart renderer for report embedding.

Generates chart images as PNG bytes for PDF and Excel exports.
"""

import io
from typing import Optional

import matplotlib
matplotlib.use("Agg")

from app.services.analytics_service import ChartSeries
from app.ui.chart_theme import create_figure, CHART_COLORS, PIE_PALETTE


def render_chart_to_png(series: ChartSeries, *, width: float = 6.0, height: float = 3.5) -> Optional[bytes]:
    """
    Render a ChartSeries to PNG image bytes.

    Returns:
        PNG bytes, or None if the series has no data.
    """
    if not series.has_data:
        return None

    figure, axes = create_figure(figsize=(width, height))

    if series.chart_type == "bar":
        axes.bar(
            series.labels,
            series.values,
            color=series.color or CHART_COLORS["danger"],
            edgecolor=CHART_COLORS["border"],
            alpha=0.85,
        )
        axes.set_ylabel(series.y_label)
        axes.tick_params(axis="x", rotation=45)
    elif series.chart_type == "pie":
        colors = PIE_PALETTE[: len(series.labels)]
        axes.pie(
            series.values,
            labels=series.labels,
            autopct="%1.1f%%",
            colors=colors,
            startangle=90,
            textprops={"color": CHART_COLORS["text"], "fontsize": 8},
        )
    elif series.chart_type == "line":
        axes.plot(
            series.labels,
            series.values,
            color=series.color or CHART_COLORS["success"],
            linewidth=2.5,
            marker="o",
            markersize=5,
        )
        axes.set_ylabel(series.y_label)
        axes.tick_params(axis="x", rotation=45)
        axes.axhline(y=0, color=CHART_COLORS["border"], linewidth=0.8, linestyle="--")
        axes.grid(True, alpha=0.2, color=CHART_COLORS["border"])

    axes.set_title(series.title, fontsize=11, fontweight="bold", pad=10)
    figure.tight_layout()

    buffer = io.BytesIO()
    figure.savefig(buffer, format="png", dpi=120, bbox_inches="tight",
                   facecolor=CHART_COLORS["background"])
    buffer.seek(0)
    png_bytes = buffer.getvalue()
    buffer.close()

    import matplotlib.pyplot as plt
    plt.close(figure)
    return png_bytes
