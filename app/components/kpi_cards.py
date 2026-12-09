"""Reusable KPI metric cards."""

import streamlit as st

from src.kpi_engine import KPIResult
from src.kpi_engine.quality import calculate_rejection_rate


def _percentage(value: float | None) -> str:
    return f"{value:.2f}%" if value is not None else "N/A"


def render_kpi_cards(
    kpis: KPIResult, *, show_quality_only: bool = False
) -> None:
    """Display production or quality KPI cards without masking undefined values."""
    rejection_rate = calculate_rejection_rate(
        kpis.total_quantity, kpis.rejected_quantity
    )
    all_metrics = [
        ("Disponibilité", _percentage(kpis.availability)),
        ("Performance", _percentage(kpis.performance)),
        ("Qualité", _percentage(kpis.quality_rate)),
        ("TRS (OEE)", _percentage(kpis.oee)),
        (
            "Temps planifié",
            f"{kpis.planned_production_time_minutes:.1f} min",
        ),
        ("Temps de fonctionnement", f"{kpis.operating_time_minutes:.1f} min"),
        ("Taux de rebut", _percentage(rejection_rate)),
    ]
    metrics = (
        [
            all_metrics[2],
            all_metrics[6],
            ("Quantité bonne", f"{kpis.good_quantity:,}"),
            ("Quantité rejetée", f"{kpis.rejected_quantity:,}"),
        ]
        if show_quality_only
        else all_metrics
    )

    for offset in range(0, len(metrics), 4):
        columns = st.columns(min(4, len(metrics) - offset))
        for column, (label, value) in zip(columns, metrics[offset : offset + 4]):
            column.metric(label, value)

    if not show_quality_only and "PERFORMANCE_ABOVE_100" in kpis.warnings:
        st.caption(
            "⚠️ La performance dépasse 100 %; vérifiez le temps de cycle idéal "
            "et les quantités importées."
        )
