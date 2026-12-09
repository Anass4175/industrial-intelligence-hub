"""Quality KPI, defect Pareto, and rejection trend page."""

import pandas as pd
import plotly.express as px
import streamlit as st

from app.components.charts import render_quality_pareto
from app.components.filters import render_filters
from app.components.kpi_cards import render_kpi_cards
from src.analytics.pareto import compute_pareto
from src.auth.authentication import AuthenticatedUserContext
from src.database.connection import tenant_session
from src.database.repositories import (
    get_production_records,
    get_quality_records,
    to_kpi_inputs,
)
from src.kpi_engine import aggregate_production_kpis


user_context = st.session_state.get("iih_user_context")
if not isinstance(user_context, AuthenticatedUserContext):
    st.error("Veuillez vous connecter pour consulter cette page.")
    st.stop()

st.title("Analyse de la qualité")
filters = render_filters(
    user_context, include_product=True, include_shift=True, key_prefix="quality"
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
    quality_records = get_quality_records(
        session,
        start_date=filters["start_date"],
        end_date=filters["end_date"],
        production_line_id=filters["production_line_id"],
    )
    quality_records = [
        quality_record
        for quality_record in quality_records
        if quality_record.production_record_id in record_ids
    ]
    quality_totals: dict[str, float] = {}
    for quality_record in quality_records:
        quality_totals[quality_record.defect_type] = (
            quality_totals.get(quality_record.defect_type, 0.0)
            + quality_record.defect_quantity
        )

    result = aggregate_production_kpis(to_kpi_inputs(records))
    rejection_rows = [
        {
            "Date": record.production_date,
            "Rebuts": record.rejected_quantity,
            "Quantité totale": record.total_quantity,
        }
        for record in records
    ]
    quality_rows = [
        {
            "Date d'inspection": record.inspection_date,
            "Type de défaut": record.defect_type,
            "Quantité de défauts": record.defect_quantity,
            "Description": record.description or "",
        }
        for record in quality_records
    ]

render_kpi_cards(result, show_quality_only=True)
render_quality_pareto(compute_pareto(quality_totals))
st.subheader("Évolution des rebuts")
rejection_frame = pd.DataFrame(rejection_rows)
if rejection_frame.empty:
    st.info("Aucune donnée de rebut pour cette période.")
else:
    rejection_frame = (
        rejection_frame.groupby("Date", as_index=False)[["Rebuts", "Quantité totale"]]
        .sum()
        .sort_values("Date")
    )
    figure = px.line(
        rejection_frame,
        x="Date",
        y=["Rebuts", "Quantité totale"],
        markers=True,
        title="Évolution des quantités produites et rejetées",
        labels={"value": "Quantité", "variable": "Indicateur"},
    )
    st.plotly_chart(figure, width="stretch")

st.subheader("Enregistrements qualité")
if quality_rows:
    st.dataframe(pd.DataFrame(quality_rows), width="stretch", hide_index=True)
else:
    st.info("Aucun enregistrement qualité pour ces filtres.")
