"""Generate tenant-scoped production reports as PDF documents."""

from datetime import date, datetime, timezone
from io import BytesIO
from uuid import UUID
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import (
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

from src.analytics.pareto import compute_pareto
from src.analytics.production_analytics import analyze_production_period
from src.auth.authentication import AuthenticatedUserContext
from src.auth.permissions import Permission, require_permission
from src.database.connection import tenant_session
from src.database.repositories.production_repository import (
    get_downtime_events,
    get_quality_records,
)


def _safe_paragraph(value: object, style: ParagraphStyle) -> Paragraph:
    return Paragraph(escape(str(value)), style)


def _make_table(rows: list[list[object]], widths: list[float]) -> Table:
    table = Table(rows, colWidths=widths, repeatRows=1, hAlign="LEFT")
    table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1F4E78")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("GRID", (0, 0), (-1, -1), 0.35, colors.HexColor("#B7C9D6")),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F2F6F9")]),
                ("LEFTPADDING", (0, 0), (-1, -1), 5),
                ("RIGHTPADDING", (0, 0), (-1, -1), 5),
                ("TOPPADDING", (0, 0), (-1, -1), 4),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
            ]
        )
    )
    return table


def export_production_pdf(
    user_context: AuthenticatedUserContext,
    start_date: date | None = None,
    end_date: date | None = None,
    production_line_id: UUID | None = None,
) -> bytes:
    """Export a readable production KPI, downtime, and quality PDF report."""
    require_permission(user_context.role, Permission.EXPORT_REPORTS)

    with tenant_session(user_context.organization_id) as session:
        analysis = analyze_production_period(
            session,
            start_date=start_date,
            end_date=end_date,
            production_line_id=production_line_id,
        )
        downtime_events = get_downtime_events(
            session,
            start_date=start_date,
            end_date=end_date,
            production_line_id=production_line_id,
        )
        quality_records = get_quality_records(
            session,
            start_date=start_date,
            end_date=end_date,
            production_line_id=production_line_id,
        )
        downtime_pareto = list(analysis["downtime_pareto"])
        quality_counts: dict[str, float] = {}
        for record in quality_records:
            quality_counts[record.defect_type] = (
                quality_counts.get(record.defect_type, 0.0)
                + record.defect_quantity
            )
        quality_pareto = compute_pareto(quality_counts)
        total_rejected = sum(record.defect_quantity for record in quality_records)
        total_downtime = sum(float(event.duration_minutes) for event in downtime_events)
        kpis = analysis["kpis"]

    output = BytesIO()
    document = SimpleDocTemplate(
        output,
        pagesize=A4,
        rightMargin=18 * mm,
        leftMargin=18 * mm,
        topMargin=16 * mm,
        bottomMargin=16 * mm,
        title=f"Rapport de production - {user_context.organization_name}",
        author="Industrial Intelligence Hub",
        pageCompression=0,
    )
    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        "ReportTitle",
        parent=styles["Title"],
        alignment=TA_CENTER,
        textColor=colors.HexColor("#1F4E78"),
        spaceAfter=8,
    )
    heading_style = styles["Heading2"]
    body_style = styles["BodyText"]
    small_style = ParagraphStyle(
        "SmallTableText", parent=styles["BodyText"], fontSize=8, leading=10
    )

    period = f"{start_date or 'Toutes dates'} - {end_date or 'Toutes dates'}"
    line_filter = str(production_line_id) if production_line_id else "Toutes les lignes"
    generated_at = datetime.now(timezone.utc).isoformat(timespec="seconds")
    story = [
        _safe_paragraph(user_context.organization_name, title_style),
        _safe_paragraph("Rapport de production", heading_style),
        _safe_paragraph(f"Période : {period}", body_style),
        _safe_paragraph(f"Filtre ligne : {line_filter}", body_style),
        _safe_paragraph(f"Généré le : {generated_at}", body_style),
        Spacer(1, 8),
        _safe_paragraph("Indicateurs clés", heading_style),
    ]

    kpi_rows: list[list[object]] = [["Indicateur", "Résultat"]]
    for label, value in (
        ("Disponibilité", kpis.availability),
        ("Performance", kpis.performance),
        ("Qualité", kpis.quality_rate),
        ("TRS (OEE)", kpis.oee),
    ):
        kpi_rows.append(
            [label, f"{value:.2f}%" if value is not None else "N/A"]
        )
    story.append(_make_table(kpi_rows, [85 * mm, 55 * mm]))
    story.extend(
        [
            Spacer(1, 8),
            _safe_paragraph("Synthèse Pareto des arrêts", heading_style),
        ]
    )
    downtime_rows: list[list[object]] = [
        ["Catégorie", "Durée (min)", "Part (%)", "Cumul (%)"]
    ]
    downtime_rows.extend(
        [
            [
                item.category,
                f"{item.value:.2f}",
                f"{item.share_pct:.2f}%",
                f"{item.cumulative_pct:.2f}%",
            ]
            for item in downtime_pareto
        ]
        or [["Aucune donnée", "0.00", "0.00%", "0.00%"]]
    )
    story.append(_make_table(downtime_rows, [66 * mm, 28 * mm, 28 * mm, 28 * mm]))
    story.append(
        _safe_paragraph(
            f"Durée totale des arrêts : {total_downtime:.2f} minutes.",
            body_style,
        )
    )
    story.extend(
        [
            Spacer(1, 8),
            _safe_paragraph("Synthèse qualité", heading_style),
            _safe_paragraph(
                f"Quantité totale des défauts enregistrés : {total_rejected}.",
                body_style,
            ),
        ]
    )
    quality_rows: list[list[object]] = [
        ["Type de défaut", "Quantité", "Part (%)", "Cumul (%)"]
    ]
    quality_rows.extend(
        [
            [
                item.category,
                f"{item.value:g}",
                f"{item.share_pct:.2f}%",
                f"{item.cumulative_pct:.2f}%",
            ]
            for item in quality_pareto
        ]
        or [["Aucune donnée", "0", "0.00%", "0.00%"]]
    )
    story.append(_make_table(quality_rows, [66 * mm, 28 * mm, 28 * mm, 28 * mm]))
    story.append(Spacer(1, 6))
    story.append(
        _safe_paragraph(
            f"Nombre d'événements d'arrêt : {len(downtime_events)} ; "
            f"nombre d'enregistrements qualité : {len(quality_records)}.",
            small_style,
        )
    )
    document.build(story)
    return output.getvalue()
