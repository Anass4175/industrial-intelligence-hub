"""Generate tenant-scoped production reports as Excel workbooks."""

from datetime import date, datetime, timezone
from io import BytesIO
from uuid import UUID

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from sqlalchemy import select

from src.analytics.pareto import compute_pareto
from src.analytics.production_analytics import analyze_production_period
from src.auth.authentication import AuthenticatedUserContext
from src.auth.permissions import Permission, require_permission
from src.database.connection import tenant_session
from src.database.models import (
    ProductionLine,
    ProductionRecord,
    Product,
    Shift,
)
from src.database.repositories.production_repository import (
    get_downtime_events,
    get_production_records,
    get_quality_records,
)

_SHEETS = (
    "Summary",
    "Production Records",
    "Downtime Analysis",
    "Quality Records",
    "KPI Definitions",
)


def _format_timestamp(value: datetime) -> str:
    return value.isoformat(timespec="seconds")


def _pareto_values(pareto_items: list) -> list[tuple[str, float, float, float]]:
    return [
        (item.category, item.value, item.share_pct, item.cumulative_pct)
        for item in pareto_items
    ]


def _style_sheet(sheet) -> None:
    sheet.freeze_panes = "A2"
    if sheet.max_row:
        for cell in sheet[1]:
            cell.font = Font(bold=True, color="FFFFFF")
            cell.fill = PatternFill("solid", fgColor="1F4E78")
            cell.alignment = Alignment(vertical="center")
    for column_cells in sheet.columns:
        column_letter = column_cells[0].column_letter
        max_length = max(
            (len(str(cell.value)) for cell in column_cells if cell.value is not None),
            default=10,
        )
        sheet.column_dimensions[column_letter].width = min(max(max_length + 2, 12), 42)


def export_production_excel(
    user_context: AuthenticatedUserContext,
    start_date: date | None = None,
    end_date: date | None = None,
    production_line_id: UUID | None = None,
) -> bytes:
    """Export production, downtime, quality, and KPI definitions as an XLSX."""
    require_permission(user_context.role, Permission.EXPORT_REPORTS)

    with tenant_session(user_context.organization_id) as session:
        analysis = analyze_production_period(
            session,
            start_date=start_date,
            end_date=end_date,
            production_line_id=production_line_id,
        )
        production_records = get_production_records(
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
        lines_by_id = {
            line.id: line.code
            for line in session.scalars(
                select(ProductionLine).where(
                    ProductionLine.organization_id == user_context.organization_id
                )
            ).all()
        }
        products_by_id = {
            product.id: product.code
            for product in session.scalars(
                select(Product).where(
                    Product.organization_id == user_context.organization_id
                )
            ).all()
        }
        shifts_by_id = {
            shift.id: shift.code
            for shift in session.scalars(
                select(Shift).where(
                    Shift.organization_id == user_context.organization_id
                )
            ).all()
        }
        records_by_id = {record.id: record for record in production_records}

        production_rows = [
            (
                record.production_date,
                lines_by_id.get(record.production_line_id, ""),
                products_by_id.get(record.product_id, ""),
                shifts_by_id.get(record.shift_id, "") if record.shift_id else "",
                float(record.scheduled_time_minutes),
                float(record.planned_downtime_minutes),
                float(record.unplanned_downtime_minutes),
                record.total_quantity,
                record.good_quantity,
                record.rejected_quantity,
                float(record.ideal_cycle_time_seconds),
            )
            for record in production_records
        ]
        downtime_rows = [
            (
                records_by_id[event.production_record_id].production_date,
                lines_by_id.get(
                    records_by_id[event.production_record_id].production_line_id, ""
                ),
                event.downtime_category,
                "Oui" if event.is_planned else "Non",
                _format_timestamp(event.start_time),
                _format_timestamp(event.end_time),
                float(event.duration_minutes),
                event.description or "",
            )
            for event in downtime_events
            if event.production_record_id in records_by_id
        ]
        quality_rows = [
            (
                records_by_id[record.production_record_id].production_date,
                lines_by_id.get(
                    records_by_id[record.production_record_id].production_line_id, ""
                ),
                record.inspection_date,
                record.defect_type,
                record.defect_quantity,
                record.description or "",
            )
            for record in quality_records
            if record.production_record_id in records_by_id
        ]

        downtime_pareto = _pareto_values(analysis["downtime_pareto"])
        quality_counts: dict[str, float] = {}
        for record in quality_records:
            quality_counts[record.defect_type] = (
                quality_counts.get(record.defect_type, 0.0)
                + record.defect_quantity
            )
        quality_pareto = _pareto_values(compute_pareto(quality_counts))
        line_filter = (
            lines_by_id.get(production_line_id, str(production_line_id))
            if production_line_id is not None
            else "Toutes les lignes"
        )
        kpis = analysis["kpis"]

    workbook = Workbook()
    summary = workbook.active
    summary.title = "Summary"
    summary.append(["Industrial Intelligence Hub - Rapport de production"])
    summary.append(["Organisation", user_context.organization_name])
    summary.append(
        [
            "Période",
            f"{start_date or 'Toutes dates'} - {end_date or 'Toutes dates'}",
        ]
    )
    summary.append(["Filtre ligne", line_filter])
    summary.append(["Généré le", _format_timestamp(datetime.now(timezone.utc))])
    summary.append([])
    summary.append(["Indicateur", "Valeur"])
    for label, value in (
        ("Disponibilité", kpis.availability),
        ("Performance", kpis.performance),
        ("Qualité", kpis.quality_rate),
        ("TRS (OEE)", kpis.oee),
    ):
        summary.append([label, f"{value:.2f}%" if value is not None else "N/A"])

    records_sheet = workbook.create_sheet("Production Records")
    records_sheet.append(
        [
            "Production date",
            "Production line",
            "Product",
            "Shift",
            "Scheduled time (min)",
            "Planned downtime (min)",
            "Unplanned downtime (min)",
            "Total quantity",
            "Good quantity",
            "Rejected quantity",
            "Ideal cycle time (sec)",
        ]
    )
    for row in production_rows:
        records_sheet.append(list(row))

    downtime_sheet = workbook.create_sheet("Downtime Analysis")
    downtime_sheet.append(
        [
            "Production date",
            "Production line",
            "Category",
            "Planned",
            "Start",
            "End",
            "Duration (min)",
            "Description",
        ]
    )
    for row in downtime_rows:
        downtime_sheet.append(list(row))
    downtime_sheet.append([])
    downtime_sheet.append(["Downtime Pareto"])
    downtime_sheet.append(["Category", "Duration (min)", "Share (%)", "Cumulative (%)"])
    for row in downtime_pareto:
        downtime_sheet.append(list(row))

    quality_sheet = workbook.create_sheet("Quality Records")
    quality_sheet.append(
        [
            "Production date",
            "Production line",
            "Inspection date",
            "Defect type",
            "Defect quantity",
            "Description",
        ]
    )
    for row in quality_rows:
        quality_sheet.append(list(row))
    quality_sheet.append([])
    quality_sheet.append(["Quality Pareto"])
    quality_sheet.append(["Defect type", "Quantity", "Share (%)", "Cumulative (%)"])
    for row in quality_pareto:
        quality_sheet.append(list(row))

    definitions_sheet = workbook.create_sheet("KPI Definitions")
    definitions_sheet.append(["KPI", "Official formula"])
    for label, formula in (
        (
            "Disponibilité",
            "Temps de fonctionnement / Temps de production planifié x 100",
        ),
        (
            "Performance",
            "Temps de production idéal / Temps de fonctionnement x 100",
        ),
        ("Qualité", "Quantité bonne / Quantité totale x 100"),
        ("TRS (OEE)", "Disponibilité x Performance x Qualité / 10 000"),
        ("Taux de rebut", "Quantité rejetée / Quantité totale x 100"),
    ):
        definitions_sheet.append([label, formula])

    for sheet in workbook.worksheets:
        _style_sheet(sheet)
    summary.freeze_panes = "A7"

    output = BytesIO()
    workbook.save(output)
    return output.getvalue()
