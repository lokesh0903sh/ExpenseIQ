"""
Reusable matplotlib chart panel widget.

Renders bar, pie, and line charts with interactive toolbar and PNG export.
"""

from typing import Optional

from PySide2.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QPushButton, QLabel, QFileDialog,
)
from PySide2.QtCore import Qt

from matplotlib.backends.backend_qt5agg import (
    FigureCanvasQTAgg,
    NavigationToolbar2QT,
)
from matplotlib.figure import Figure

from app.services.analytics_service import ChartSeries
from app.ui.chart_theme import (
    create_figure,
    apply_dark_theme,
    CHART_COLORS,
    PIE_PALETTE,
)
from app.utils.constants import Colors


class ChartPanel(QWidget):
    """
    Interactive chart panel with matplotlib canvas, toolbar, and export.

    Supports bar, pie, and line chart types with hover tooltips.
    """

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self._figure: Optional[Figure] = None
        self._canvas: Optional[FigureCanvasQTAgg] = None
        self._toolbar: Optional[NavigationToolbar2QT] = None
        self._annotation = None
        self._hover_artists = []
        self._setup_ui()

    def _setup_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(8)

        header = QHBoxLayout()
        self._title_label = QLabel()
        self._title_label.setStyleSheet(f"""
            color: {Colors.TEXT};
            font-size: 15px;
            font-weight: 700;
        """)
        header.addWidget(self._title_label)
        header.addStretch()

        export_btn = QPushButton("Export PNG")
        export_btn.setCursor(Qt.PointingHandCursor)
        export_btn.setStyleSheet(f"""
            QPushButton {{
                background-color: {Colors.CARD};
                border: 1px solid {Colors.BORDER};
                border-radius: 6px;
                color: {Colors.TEXT};
                font-size: 12px;
                font-weight: 600;
                padding: 6px 14px;
            }}
            QPushButton:hover {{
                border-color: {Colors.PRIMARY};
                color: {Colors.PRIMARY};
            }}
        """)
        export_btn.clicked.connect(self._export_png)
        header.addWidget(export_btn)
        layout.addLayout(header)

        self._canvas_container = QWidget()
        self._canvas_layout = QVBoxLayout(self._canvas_container)
        self._canvas_layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(self._canvas_container, stretch=1)

        self._empty_label = QLabel("No data available for this chart.")
        self._empty_label.setAlignment(Qt.AlignCenter)
        self._empty_label.setStyleSheet(f"""
            color: {Colors.TEXT_MUTED};
            font-size: 13px;
            padding: 40px;
            background-color: {Colors.CARD};
            border: 1px dashed {Colors.BORDER};
            border-radius: 12px;
        """)
        self._empty_label.setVisible(False)
        layout.addWidget(self._empty_label)

    def render(self, series: ChartSeries) -> None:
        """Render a chart from the given ChartSeries data."""
        self._title_label.setText(series.title)
        self._clear_canvas()

        if not series.has_data:
            self._empty_label.setVisible(True)
            return

        self._empty_label.setVisible(False)
        self._figure, axes = create_figure()

        if series.chart_type == "bar":
            self._render_bar(axes, series)
        elif series.chart_type == "pie":
            self._render_pie(axes, series)
        elif series.chart_type == "line":
            self._render_line(axes, series)

        self._figure.tight_layout()
        self._canvas = FigureCanvasQTAgg(self._figure)
        self._toolbar = NavigationToolbar2QT(self._canvas, self)
        self._canvas_layout.addWidget(self._toolbar)
        self._canvas_layout.addWidget(self._canvas)
        self._connect_hover(axes, series)

    def _render_bar(self, axes, series: ChartSeries) -> None:
        color = series.color or CHART_COLORS["danger"]
        bars = axes.bar(
            series.labels,
            series.values,
            color=color,
            edgecolor=CHART_COLORS["border"],
            linewidth=0.5,
            alpha=0.85,
        )
        self._hover_artists = list(bars)
        axes.set_xlabel(series.x_label)
        axes.set_ylabel(series.y_label)
        axes.set_title(series.title, fontsize=12, fontweight="bold", pad=12)
        axes.tick_params(axis="x", rotation=45)
        self._style_axes(axes)

    def _render_pie(self, axes, series: ChartSeries) -> None:
        colors = PIE_PALETTE[: len(series.labels)]
        wedges, texts, autotexts = axes.pie(
            series.values,
            labels=series.labels,
            autopct="%1.1f%%",
            colors=colors,
            startangle=90,
            pctdistance=0.75,
            textprops={"color": CHART_COLORS["text"], "fontsize": 9},
        )
        for autotext in autotexts:
            autotext.set_color(CHART_COLORS["text"])
            autotext.set_fontsize(8)
        self._hover_artists = list(wedges)
        axes.set_title(series.title, fontsize=12, fontweight="bold", pad=12)
        apply_dark_theme(self._figure, axes)

    def _render_line(self, axes, series: ChartSeries) -> None:
        color = series.color or CHART_COLORS["success"]
        line, = axes.plot(
            series.labels,
            series.values,
            color=color,
            linewidth=2.5,
            marker="o",
            markersize=6,
            markerfacecolor=color,
            markeredgecolor=CHART_COLORS["text"],
            markeredgewidth=1,
        )
        self._hover_artists = [line]
        axes.set_xlabel(series.x_label)
        axes.set_ylabel(series.y_label)
        axes.set_title(series.title, fontsize=12, fontweight="bold", pad=12)
        axes.tick_params(axis="x", rotation=45)
        axes.axhline(y=0, color=CHART_COLORS["border"], linewidth=0.8, linestyle="--")
        self._style_axes(axes)
        axes.grid(True, alpha=0.2, color=CHART_COLORS["border"])

    def _style_axes(self, axes) -> None:
        axes.spines["top"].set_visible(False)
        axes.spines["right"].set_visible(False)

    def _connect_hover(self, axes, series: ChartSeries) -> None:
        """Enable interactive hover tooltips on chart elements."""

        def on_hover(event):
            if event.inaxes != axes:
                if self._annotation:
                    self._annotation.set_visible(False)
                    self._canvas.draw_idle()
                return

            if series.chart_type == "bar":
                for i, artist in enumerate(self._hover_artists):
                    if artist.contains(event)[0]:
                        self._show_tooltip(
                            axes,
                            artist.get_x() + artist.get_width() / 2,
                            artist.get_height(),
                            f"{series.labels[i]}\n₹{series.values[i]:,.2f}",
                        )
                        return
            elif series.chart_type == "pie":
                for i, wedge in enumerate(self._hover_artists):
                    if wedge.contains(event)[0]:
                        total = sum(series.values)
                        pct = series.values[i] / total * 100 if total else 0
                        self._show_tooltip(
                            axes,
                            event.xdata or 0,
                            event.ydata or 0,
                            f"{series.labels[i]}\n₹{series.values[i]:,.2f} ({pct:.1f}%)",
                        )
                        return
            elif series.chart_type == "line":
                if self._hover_artists and self._hover_artists[0].contains(event)[0]:
                    idx = min(
                        range(len(series.labels)),
                        key=lambda i: abs(i - (event.xdata or 0)),
                    )
                    self._show_tooltip(
                        axes,
                        idx,
                        series.values[idx],
                        f"{series.labels[idx]}\n₹{series.values[idx]:,.2f}",
                    )
                    return

            if self._annotation:
                self._annotation.set_visible(False)
                self._canvas.draw_idle()

        self._canvas.mpl_connect("motion_notify_event", on_hover)

    def _show_tooltip(self, axes, x, y, text: str) -> None:
        if self._annotation is None:
            self._annotation = axes.annotate(
                "",
                xy=(x, y),
                xytext=(10, 10),
                textcoords="offset points",
                bbox=dict(
                    boxstyle="round,pad=0.4",
                    facecolor=CHART_COLORS["card"],
                    edgecolor=CHART_COLORS["primary"],
                    alpha=0.95,
                ),
                color=CHART_COLORS["text"],
                fontsize=9,
            )
        self._annotation.xy = (x, y)
        self._annotation.set_text(text)
        self._annotation.set_visible(True)
        self._canvas.draw_idle()

    def _export_png(self) -> None:
        """Export the current chart as a PNG file."""
        if self._figure is None:
            return

        filepath, _ = QFileDialog.getSaveFileName(
            self,
            "Export Chart as PNG",
            f"{self._title_label.text().replace(' ', '_').lower()}.png",
            "PNG Images (*.png)",
        )
        if filepath:
            if not filepath.endswith(".png"):
                filepath += ".png"
            self._figure.savefig(
                filepath,
                dpi=150,
                bbox_inches="tight",
                facecolor=CHART_COLORS["background"],
            )

    def _clear_canvas(self) -> None:
        """Remove existing canvas and toolbar."""
        self._annotation = None
        self._hover_artists = []
        if self._toolbar:
            self._toolbar.deleteLater()
            self._toolbar = None
        if self._canvas:
            self._canvas_layout.removeWidget(self._canvas)
            self._canvas.deleteLater()
            self._canvas = None
        self._figure = None
