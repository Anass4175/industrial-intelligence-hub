"""Tenant-scoped overview dashboard."""

from datetime import date
from uuid import UUID

import pandas as pd
import streamlit as st

from app.components.charts import (
    render_downtime_pareto,
    render_kpi_comparison,
    render_oee_trend,
    render_production_trend,
    render_quality_pareto,
)
from app.components.filters import render_filters
from app.components.kpi_cards import render_kpi_cards
from src.analytics.pareto import compute_pareto
from src.analytics.production_analytics import analyze_production_period
from src.auth.authentication import AuthenticatedUserContext
from src.auth.permissions import Permission, has_permission
from src.database.connection import tenant_session
from src.database.models import ProductionRecord
from src.database.repositories import (
    get_downtime_events,
    get_production_lines,
    get_production_records,
    get_quality_records,
    to_kpi_inputs,
)
from src.kpi_engine import aggregate_production_kpis, calculate_production_kpis
from src.reporting.excel_export import export_production_excel
from src.reporting.pdf_export import export_production_pdf


def _record_data(
    records: list[ProductionRecord], line_codes: dict[object, str]
) -> tuple[pd.DataFrame, pd.DataFrame]:
    rows: list[dict[str, object]] = []
    for record, kpi_input in zip(records, to_kpi_inputs(records)):
        result = calculate_production_kpis(kpi_input)
        rows.append(
            {
                "production_date": record.production_date,
                "production_line_code": line_codes.get(
                    record.production_line_id, "Inconnue"
                ),
                "total_quantity": record.total_quantity,
                "good_quantity": record.good_quantity,
                "rejected_quantity": record.rejected_quantity,
                "oee": result.oee,
            }
        )
    frame = pd.DataFrame(rows)
    if frame.empty:
        return frame, frame

    trend = (
        frame.groupby(["production_date", "production_line_code"], as_index=False)[
            ["total_quantity", "good_quantity", "rejected_quantity"]
        ]
        .sum()
        .sort_values("production_date")
    )
    oee_trend = (
        frame.groupby(["production_date", "production_line_code"], as_index=False)[
            "oee"
        ]
        .mean()
        .sort_values("production_date")
    )
    return trend, oee_trend


def _prepare_downloads(
    user_context: AuthenticatedUserContext,
    start_date: date | None,
    end_date: date | None,
    production_line_id: UUID | None,
) -> None:
    st.subheader("Téléchargements")
    columns = st.columns(2)
    with columns[0]:
        if st.button("Préparer le rapport Excel", key="prepare_excel"):
            st.session_state["iih_excel_report"] = export_production_excel(
                user_context,
                start_date=start_date,
                end_date=end_date,
                production_line_id=production_line_id,
            )
        if "iih_excel_report" in st.session_state:
            st.download_button(
                "Télécharger Excel",
                st.session_state["iih_excel_report"],
                file_name="rapport_production.xlsx",
                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                key="download_excel",
            )
    with columns[1]:
        if st.button("Préparer le rapport PDF", key="prepare_pdf"):
            st.session_state["iih_pdf_report"] = export_production_pdf(
                user_context,
                start_date=start_date,
                end_date=end_date,
                production_line_id=production_line_id,
            )
        if "iih_pdf_report" in st.session_state:
            st.download_button(
                "Télécharger PDF",
                st.session_state["iih_pdf_report"],
                file_name="rapport_production.pdf",
                mime="application/pdf",
                key="download_pdf",
            )


user_context = st.session_state.get("iih_user_context")
if not isinstance(user_context, AuthenticatedUserContext):
    st.error("Veuillez vous connecter pour consulter cette page.")
    st.stop()

st.title("Vue d’ensemble")
filters = render_filters(user_context, key_prefix="overview")
can_view_production = has_permission(
    user_context.role, Permission.VIEW_PRODUCTION_KPIS
)
can_view_quality = has_permission(user_context.role, Permission.VIEW_QUALITY_KPIS)
can_export = has_permission(user_context.role, Permission.EXPORT_REPORTS)

with tenant_session(user_context.organization_id) as session:
    records = get_production_records(
        session,
        start_date=filters["start_date"],
        end_date=filters["end_date"],
        production_line_id=filters["production_line_id"],
    )
    line_codes = {line.id: line.code for line in get_production_lines(session)}

    if can_view_production:
        analysis = analyze_production_period(
            session,
            start_date=filters["start_date"],
            end_date=filters["end_date"],
            production_line_id=filters["production_line_id"],
        )
        downtime_events = get_downtime_events(
            session,
            start_date=filters["start_date"],
            end_date=filters["end_date"],
            production_line_id=filters["production_line_id"],
        )
        downtime_data = analysis["downtime_pareto"]
        kpis = analysis["kpis"]
        production_trend, oee_trend = _record_data(records, line_codes)
    else:
        downtime_events = []
        downtime_data = []
        production_trend = pd.DataFrame()
        oee_trend = pd.DataFrame()
        kpis = aggregate_production_kpis(to_kpi_inputs(records))

    if can_view_quality:
        quality_records = get_quality_records(
            session,
            start_date=filters["start_date"],
            end_date=filters["end_date"],
            production_line_id=filters["production_line_id"],
        )
        quality_totals: dict[str, float] = {}
        for quality_record in quality_records:
            quality_totals[quality_record.defect_type] = (
                quality_totals.get(quality_record.defect_type, 0.0)
                + quality_record.defect_quantity
            )
        quality_pareto = compute_pareto(quality_totals)
    else:
        quality_pareto = []

if can_view_production:
    render_kpi_cards(kpis)
    left, right = st.columns(2)
    with left:
        render_production_trend(production_trend)
        render_kpi_comparison(
            {
                "Disponibilité": kpis.availability,
                "Performance": kpis.performance,
                "Qualité": kpis.quality_rate,
            }
        )
    with right:
        render_oee_trend(oee_trend)
        render_downtime_pareto(downtime_data)
if can_view_quality:
    if not can_view_production:
        render_kpi_cards(kpis, show_quality_only=True)
    render_quality_pareto(quality_pareto)

if can_export:
    _prepare_downloads(
        user_context,
        filters["start_date"],
        filters["end_date"],
        filters["production_line_id"],
    )
