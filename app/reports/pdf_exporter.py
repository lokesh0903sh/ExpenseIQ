"""
Professional PDF report template using ReportLab.

Generates branded financial reports with summary cards, charts, and tables.
"""

import io
from typing import List, Optional

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle,
    Image, PageBreak,
)

from app.services.report_service import ReportData, ReportType
from app.reports.chart_renderer import render_chart_to_png
from app.utils.formatters import format_currency


# Brand colors
BRAND_PRIMARY = colors.HexColor("#3B82F6")
BRAND_DARK = colors.HexColor("#0F172A")
BRAND_CARD = colors.HexColor("#1E293B")
BRAND_TEXT = colors.HexColor("#F8FAFC")
BRAND_MUTED = colors.HexColor("#94A3B8")
BRAND_SUCCESS = colors.HexColor("#22C55E")
BRAND_DANGER = colors.HexColor("#EF4444")
BRAND_BORDER = colors.HexColor("#334155")


class PDFReportExporter:
    """Generates professional PDF reports from ReportData."""

    def export(self, report: ReportData, filepath: str) -> None:
        """Write a complete PDF report to the given file path."""
        doc = SimpleDocTemplate(
            filepath,
            pagesize=A4,
            rightMargin=0.6 * inch,
            leftMargin=0.6 * inch,
            topMargin=0.6 * inch,
            bottomMargin=0.6 * inch,
        )
        styles = self._build_styles()
        story = []

        story.extend(self._build_header(report, styles))
        story.append(Spacer(1, 0.2 * inch))
        story.extend(self._build_summary_cards(report))
        story.append(Spacer(1, 0.25 * inch))
        story.extend(self._build_charts(report))
        story.append(Spacer(1, 0.25 * inch))

        if not report.category_df.empty:
            story.extend(self._build_section_title("Category Breakdown", styles))
            story.append(self._build_table(
                [report.category_df.columns.tolist()] + report.category_df.values.tolist()
            ))
            story.append(Spacer(1, 0.2 * inch))

        if not report.transactions_df.empty:
            story.extend(self._build_section_title("Transaction Details", styles))
            rows = [report.transactions_df.columns.tolist()]
            rows += report.transactions_df.head(50).values.tolist()
            story.append(self._build_table(rows))
            if len(report.transactions_df) > 50:
                story.append(Spacer(1, 0.1 * inch))
                story.append(Paragraph(
                    f"<i>Showing 50 of {len(report.transactions_df)} transactions.</i>",
                    styles["muted"],
                ))

        story.extend(self._build_footer(report, styles))
        doc.build(story)

    def _build_styles(self) -> dict:
        base = getSampleStyleSheet()
        return {
            "title": ParagraphStyle(
                "ReportTitle",
                parent=base["Heading1"],
                fontSize=22,
                textColor=BRAND_PRIMARY,
                spaceAfter=4,
                fontName="Helvetica-Bold",
            ),
            "subtitle": ParagraphStyle(
                "ReportSubtitle",
                parent=base["Normal"],
                fontSize=11,
                textColor=BRAND_MUTED,
                spaceAfter=2,
            ),
            "section": ParagraphStyle(
                "Section",
                parent=base["Heading2"],
                fontSize=14,
                textColor=BRAND_DARK,
                spaceBefore=8,
                spaceAfter=8,
                fontName="Helvetica-Bold",
            ),
            "muted": ParagraphStyle(
                "Muted",
                parent=base["Normal"],
                fontSize=9,
                textColor=BRAND_MUTED,
            ),
            "body": ParagraphStyle(
                "Body",
                parent=base["Normal"],
                fontSize=10,
                textColor=BRAND_DARK,
            ),
        }

    def _build_header(self, report: ReportData, styles: dict) -> list:
        elements = [
            Paragraph("ExpenseIQ", styles["title"]),
            Paragraph(report.title, styles["section"]),
            Paragraph(f"Period: {report.period_label}", styles["subtitle"]),
            Paragraph(f"Prepared for: {report.username}", styles["subtitle"]),
            Paragraph(
                f"Generated: {report.generated_at.strftime('%d %b %Y at %H:%M')}",
                styles["muted"],
            ),
        ]
        return elements

    def _build_summary_cards(self, report: ReportData) -> list:
        """Render summary metrics as a styled table grid."""
        if not report.summary_cards:
            return []

        card_data = []
        for card in report.summary_cards:
            card_data.append([
                Paragraph(f"<b>{card.title}</b>", self._card_label_style()),
                Paragraph(f"<font color='{card.accent}'><b>{card.value}</b></font>",
                          self._card_value_style()),
            ])

        # Layout as 2x2 grid
        rows = []
        for i in range(0, len(card_data), 2):
            row = []
            row.append(self._make_card_cell(card_data[i]))
            if i + 1 < len(card_data):
                row.append(self._make_card_cell(card_data[i + 1]))
            else:
                row.append("")
            rows.append(row)

        table = Table(rows, colWidths=[3.3 * inch, 3.3 * inch], rowHeights=[0.7 * inch] * len(rows))
        table.setStyle(TableStyle([
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("LEFTPADDING", (0, 0), (-1, -1), 8),
            ("RIGHTPADDING", (0, 0), (-1, -1), 8),
        ]))
        return [table]

    def _make_card_cell(self, card_content: list) -> Table:
        inner = Table([card_content], colWidths=[1.5 * inch, 1.5 * inch])
        inner.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#F1F5F9")),
            ("BOX", (0, 0), (-1, -1), 0.5, BRAND_BORDER),
            ("TOPPADDING", (0, 0), (-1, -1), 8),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
            ("LEFTPADDING", (0, 0), (-1, -1), 10),
            ("ROUNDEDCORNERS", [4, 4, 4, 4]),
        ]))
        return inner

    def _build_charts(self, report: ReportData) -> list:
        """Embed chart images based on report type."""
        elements = []
        charts = self._charts_for_report(report)

        for series in charts:
            png = render_chart_to_png(series)
            if png:
                img = Image(io.BytesIO(png), width=6.5 * inch, height=3.2 * inch)
                elements.append(img)
                elements.append(Spacer(1, 0.15 * inch))

        return elements

    def _charts_for_report(self, report: ReportData) -> list:
        if report.report_type == ReportType.MONTHLY_EXPENSE:
            return [report.category_breakdown, report.monthly_expenses]
        if report.report_type == ReportType.YEARLY_SUMMARY:
            return [report.monthly_expenses, report.savings_trend, report.category_breakdown]
        return [report.category_breakdown, report.monthly_expenses]

    def _build_section_title(self, title: str, styles: dict) -> list:
        return [Paragraph(title, styles["section"])]

    def _build_table(self, data: list) -> Table:
        if not data:
            return Table([[]])

        table = Table(data, repeatRows=1)
        table.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), BRAND_PRIMARY),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
            ("FONTSIZE", (0, 0), (-1, 0), 10),
            ("BOTTOMPADDING", (0, 0), (-1, 0), 8),
            ("TOPPADDING", (0, 0), (-1, 0), 8),
            ("FONTSIZE", (0, 1), (-1, -1), 9),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F8FAFC")]),
            ("GRID", (0, 0), (-1, -1), 0.25, BRAND_BORDER),
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("TOPPADDING", (0, 1), (-1, -1), 5),
            ("BOTTOMPADDING", (0, 1), (-1, -1), 5),
        ]))
        return table

    def _build_footer(self, report: ReportData, styles: dict) -> list:
        return [
            Spacer(1, 0.3 * inch),
            Paragraph(
                "— ExpenseIQ Financial Report — Confidential",
                styles["muted"],
            ),
        ]

    @staticmethod
    def _card_label_style() -> ParagraphStyle:
        return ParagraphStyle("CardLabel", fontSize=9, textColor=BRAND_MUTED)

    @staticmethod
    def _card_value_style() -> ParagraphStyle:
        return ParagraphStyle("CardValue", fontSize=13, fontName="Helvetica-Bold")
