"""Production-period analytics orchestration."""

from datetime import date
from typing import TypedDict
from uuid import UUID

from sqlalchemy.orm import Session

from src.analytics.pareto import ParetoItem, compute_pareto
from src.database.repositories import (
    get_downtime_events,
    get_production_records,
    to_kpi_inputs,
)
from src.kpi_engine import KPIResult, aggregate_production_kpis


class ProductionPeriodAnalysis(TypedDict):
    """KPIs and downtime Pareto data for a production period."""

    kpis: KPIResult
    downtime_pareto: list[ParetoItem]


def analyze_production_period(
    session: Session,
    start_date: date | None = None,
    end_date: date | None = None,
    production_line_id: UUID | None = None,
) -> ProductionPeriodAnalysis:
    """Aggregate production KPIs and downtime Pareto data for a period."""
    records = get_production_records(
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

    downtime_by_category: dict[str, float] = {}
    for event in downtime_events:
        downtime_by_category[event.downtime_category] = (
            downtime_by_category.get(event.downtime_category, 0.0)
            + float(event.duration_minutes)
        )

    return {
        "kpis": aggregate_production_kpis(to_kpi_inputs(records)),
        "downtime_pareto": compute_pareto(downtime_by_category),
    }
