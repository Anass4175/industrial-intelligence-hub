"""Production records and downtime analysis page."""

import pandas as pd
import streamlit as st

from app.components.charts import render_downtime_pareto, render_oee_trend
from app.components.filters import render_filters
from app.components.kpi_cards import render_kpi_cards
from src.analytics.pareto import compute_pareto
from src.auth.authentication import AuthenticatedUserContext
from src.database.connection import tenant_session
from src.database.models import ProductionRecord
from src.database.repositories import (
    get_downtime_events,
    get_production_lines,
    get_production_records,
    get_products,
    get_shifts,
    to_kpi_inputs,
)
from src.kpi_engine import aggregate_production_kpis, calculate_production_kpis


user_context = st.session_state.get("iih_user_context")
if not isinstance(user_context, AuthenticatedUserContext):
    st.error("Veuillez vous connecter pour consulter cette page.")
    st.stop()

st.title("Analyse de la production")
filters = render_filters(
    user_context, include_product=True, include_shift=True, key_prefix="production"
)

with tenant_session(user_context.organization_id) as session:
    records = get_production_records(
        session,
        start_date=filters["start_date"],
        end_date=filters["end_date"],
        production_line_id=filters["production_line_id"],
        product_id=filters["product_id"],
        shift_id=filters["shift_id"],
    )
    record_ids = {record.id for record in records}
    lines_by_id = {line.id: line.code for line in get_production_lines(session)}
    products_by_id = {product.id: product.code for product in get_products(session)}
    shifts_by_id = {shift.id: shift.code for shift in get_shifts(session)}
    all_events = get_downtime_events(
        session,
        start_date=filters["start_date"],
        end_date=filters["end_date"],
        production_line_id=filters["production_line_id"],
    )
    events = [event for event in all_events if event.production_record_id in record_ids]
    downtime_totals: dict[str, float] = {}
    for event in events:
        downtime_totals[event.downtime_category] = (
            downtime_totals.get(event.downtime_category, 0.0)
            + float(event.duration_minutes)
        )

    result = aggregate_production_kpis(to_kpi_inputs(records))
    production_rows: list[dict[str, object]] = []
    trend_rows: list[dict[str, object]] = []
    for record in records:
        production_rows.append(
            {
                "Date": record.production_date,
                "Ligne": lines_by_id.get(record.production_line_id, ""),
                "Produit": products_by_id.get(record.product_id, ""),
                "Équipe": shifts_by_id.get(record.shift_id, "")
                if record.shift_id
                else "",
                "Temps planifié (min)": float(record.scheduled_time_minutes),
                "Arrêt planifié (min)": float(record.planned_downtime_minutes),
                "Arrêt non planifié (min)": float(record.unplanned_downtime_minutes),
                "Quantité totale": record.total_quantity,
                "Quantité bonne": record.good_quantity,
                "Quantité rejetée": record.rejected_quantity,
            }
        )
        single_result = calculate_production_kpis(to_kpi_inputs([record])[0])
        trend_rows.append(
            {
                "production_date": record.production_date,
                "production_line_code": lines_by_id.get(
                    record.production_line_id, "Inconnue"
                ),
                "oee": single_result.oee,
            }
        )
    downtime_rows = [
        {
            "Date": record.production_date,
            "Catégorie": event.downtime_category,
            "Planifié": "Oui" if event.is_planned else "Non",
            "Durée (min)": float(event.duration_minutes),
            "Description": event.description or "",
        }
        for event in events
        for record in records
        if record.id == event.production_record_id
    ]

render_kpi_cards(result)
render_oee_trend(pd.DataFrame(trend_rows))
render_downtime_pareto(compute_pareto(downtime_totals))
st.subheader("Enregistrements de production")
if production_rows:
    st.dataframe(pd.DataFrame(production_rows), width="stretch", hide_index=True)
else:
    st.info("Aucun enregistrement de production pour ces filtres.")
st.subheader("Détail des arrêts")
if downtime_rows:
    st.dataframe(pd.DataFrame(downtime_rows), width="stretch", hide_index=True)
else:
    st.info("Aucun arrêt pour ces filtres.")
