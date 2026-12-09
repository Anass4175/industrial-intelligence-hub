"""Interactive Plotly charts used by analytics pages."""

from collections.abc import Sequence

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
from plotly.subplots import make_subplots

from src.analytics.pareto import ParetoItem


def render_production_trend(records: pd.DataFrame) -> None:
    """Plot total, good, and rejected quantities over time."""
    if records.empty:
        st.info("Aucune donnée de production pour cette période.")
        return
    figure = px.line(
        records,
        x="production_date",
        y=["total_quantity", "good_quantity", "rejected_quantity"],
        color="production_line_code" if "production_line_code" in records else None,
        markers=True,
        labels={
            "production_date": "Date",
            "value": "Quantité",
            "variable": "Indicateur",
            "production_line_code": "Ligne",
        },
        title="Évolution de la production",
    )
    st.plotly_chart(figure, width="stretch")


def render_oee_trend(records: pd.DataFrame) -> None:
    """Plot OEE percentages over time."""
    if records.empty or "oee" not in records:
        st.info("Aucune donnée de TRS pour cette période.")
        return
    figure = px.line(
        records,
        x="production_date",
        y="oee",
        color="production_line_code" if "production_line_code" in records else None,
        markers=True,
        labels={
            "production_date": "Date",
            "oee": "TRS (%)",
            "production_line_code": "Ligne",
        },
        title="Évolution du TRS",
    )
    figure.update_yaxes(ticksuffix="%", rangemode="tozero")
    st.plotly_chart(figure, width="stretch")


def render_kpi_comparison(kpis: dict[str, float | None]) -> None:
    """Compare availability, performance, and quality as percentages."""
    available_kpis = {
        label: value
        for label, value in kpis.items()
        if value is not None
    }
    if not available_kpis:
        st.info("Les KPI ne peuvent pas être calculés pour cette période.")
        return
    figure = px.bar(
        x=list(available_kpis),
        y=list(available_kpis.values()),
        labels={"x": "Indicateur", "y": "Pourcentage"},
        title="Disponibilité, performance et qualité",
        text_auto=".1f",
    )
    figure.update_yaxes(ticksuffix="%", rangemode="tozero")
    st.plotly_chart(figure, width="stretch")


def _render_pareto(
    items: Sequence[ParetoItem], *, title: str, value_label: str
) -> None:
    if not items:
        st.info(f"Aucune donnée disponible pour « {title.lower()} ».")
        return

    figure = make_subplots(specs=[[{"secondary_y": True}]])
    categories = [item.category for item in items]
    figure.add_trace(
        go.Bar(
            x=categories,
            y=[item.value for item in items],
            name=value_label,
        ),
        secondary_y=False,
    )
    figure.add_trace(
        go.Scatter(
            x=categories,
            y=[item.cumulative_pct for item in items],
            name="Cumul (%)",
            mode="lines+markers",
        ),
        secondary_y=True,
    )
    figure.update_layout(title=title, xaxis_title="Catégorie", legend_title="Mesure")
    figure.update_yaxes(title_text=value_label, secondary_y=False)
    figure.update_yaxes(
        title_text="Cumul (%)",
        ticksuffix="%",
        range=[0, 100],
        secondary_y=True,
    )
    st.plotly_chart(figure, width="stretch")


def render_downtime_pareto(items: Sequence[ParetoItem]) -> None:
    """Render downtime duration and cumulative Pareto percentage."""
    _render_pareto(items, title="Pareto des arrêts", value_label="Durée (min)")


def render_quality_pareto(items: Sequence[ParetoItem]) -> None:
    """Render defect counts and cumulative Pareto percentage."""
    _render_pareto(
        items,
        title="Pareto des défauts qualité",
        value_label="Quantité de défauts",
    )
