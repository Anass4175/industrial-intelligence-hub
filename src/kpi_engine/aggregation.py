"""Aggregation of production KPIs across multiple records."""

from collections.abc import Sequence

from src.kpi_engine.production import (
    KPIResult,
    ProductionKPIInput,
    _result_from_totals,
)


def aggregate_production_kpis(
    records: Sequence[ProductionKPIInput],
) -> KPIResult:
    """Calculate KPIs from summed production times and quantities."""
    planned_production_time = sum(
        record.scheduled_time_minutes - record.planned_downtime_minutes
        for record in records
    )
    operating_time = sum(
        record.scheduled_time_minutes
        - record.planned_downtime_minutes
        - record.unplanned_downtime_minutes
        for record in records
    )
    ideal_production_time = sum(
        record.ideal_cycle_time_seconds * record.total_quantity / 60.0
        for record in records
    )
    total_quantity = sum(record.total_quantity for record in records)
    good_quantity = sum(record.good_quantity for record in records)
    rejected_quantity = sum(record.rejected_quantity for record in records)

    return _result_from_totals(
        planned_production_time_minutes=planned_production_time,
        operating_time_minutes=operating_time,
        ideal_production_time_minutes=ideal_production_time,
        total_quantity=total_quantity,
        good_quantity=good_quantity,
        rejected_quantity=rejected_quantity,
    )
