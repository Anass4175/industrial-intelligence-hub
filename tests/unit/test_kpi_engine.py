"""Unit tests for production KPI calculations and aggregation."""

import pytest
from pydantic import ValidationError

from src.kpi_engine import (
    ProductionKPIInput,
    aggregate_production_kpis,
    calculate_production_kpis,
)


def test_case_1_normal_production() -> None:
    data = ProductionKPIInput(
        scheduled_time_minutes=420,
        planned_downtime_minutes=0,
        unplanned_downtime_minutes=60,
        ideal_cycle_time_seconds=30,
        total_quantity=600,
        good_quantity=570,
        rejected_quantity=30,
    )

    result = calculate_production_kpis(data)

    assert result.availability == pytest.approx(85.7143, rel=1e-5)
    assert result.performance == pytest.approx(83.3333, rel=1e-5)
    assert result.quality_rate == pytest.approx(95.0)
    assert result.oee == pytest.approx(67.8571, rel=1e-5)


def test_case_2_zero_downtime_gives_full_availability() -> None:
    data = ProductionKPIInput(
        scheduled_time_minutes=480,
        planned_downtime_minutes=0,
        unplanned_downtime_minutes=0,
        ideal_cycle_time_seconds=30,
        total_quantity=960,
        good_quantity=960,
        rejected_quantity=0,
    )

    result = calculate_production_kpis(data)

    assert result.availability == 100.0


def test_case_3_zero_planned_production_time_has_undefined_kpis() -> None:
    data = ProductionKPIInput(
        scheduled_time_minutes=0,
        planned_downtime_minutes=0,
        unplanned_downtime_minutes=0,
        ideal_cycle_time_seconds=30,
        total_quantity=0,
        good_quantity=0,
        rejected_quantity=0,
    )

    result = calculate_production_kpis(data)

    assert result.availability is None
    assert result.oee is None


def test_case_4_zero_operating_time() -> None:
    data = ProductionKPIInput(
        scheduled_time_minutes=480,
        planned_downtime_minutes=0,
        unplanned_downtime_minutes=480,
        ideal_cycle_time_seconds=30,
        total_quantity=500,
        good_quantity=490,
        rejected_quantity=10,
    )

    result = calculate_production_kpis(data)

    assert result.availability == 0.0
    assert result.performance is None
    assert result.oee is None


def test_case_5_performance_above_100_is_not_capped() -> None:
    data = ProductionKPIInput(
        scheduled_time_minutes=100,
        planned_downtime_minutes=0,
        unplanned_downtime_minutes=0,
        ideal_cycle_time_seconds=11,
        total_quantity=600,
        good_quantity=600,
        rejected_quantity=0,
    )

    result = calculate_production_kpis(data)

    assert result.performance == pytest.approx(110.0)
    assert "PERFORMANCE_ABOVE_100" in result.warnings


def test_case_6_invalid_quantity_reconciliation_is_rejected() -> None:
    with pytest.raises(ValidationError):
        ProductionKPIInput(
            scheduled_time_minutes=100,
            planned_downtime_minutes=0,
            unplanned_downtime_minutes=0,
            ideal_cycle_time_seconds=10,
            total_quantity=100,
            good_quantity=90,
            rejected_quantity=20,
        )


def test_case_7_aggregation_uses_sums_not_average_percentages() -> None:
    records = (
        ProductionKPIInput(
            scheduled_time_minutes=100,
            planned_downtime_minutes=0,
            unplanned_downtime_minutes=0,
            ideal_cycle_time_seconds=6,
            total_quantity=600,
            good_quantity=600,
            rejected_quantity=0,
        ),
        ProductionKPIInput(
            scheduled_time_minutes=300,
            planned_downtime_minutes=0,
            unplanned_downtime_minutes=60,
            ideal_cycle_time_seconds=12,
            total_quantity=300,
            good_quantity=270,
            rejected_quantity=30,
        ),
    )

    result = aggregate_production_kpis(records)

    assert result.planned_production_time_minutes == 400
    assert result.operating_time_minutes == 340
    assert result.ideal_production_time_minutes == 120
    assert result.total_quantity == 900
    assert result.good_quantity == 870
    assert result.rejected_quantity == 30
    assert result.availability == pytest.approx(340 / 400 * 100)
    assert result.performance == pytest.approx(120 / 340 * 100)
    assert result.quality_rate == pytest.approx(870 / 900 * 100)
    assert result.oee == pytest.approx(29.0)
    assert result.availability != pytest.approx((100 + 80) / 2)
    assert result.performance != pytest.approx((60 + 25) / 2)
    assert result.quality_rate != pytest.approx((100 + 90) / 2)
    assert result.oee != pytest.approx((60 + 18) / 2)


def test_empty_aggregation_has_no_percentage_kpis() -> None:
    result = aggregate_production_kpis(())

    assert result.availability is None
    assert result.performance is None
    assert result.quality_rate is None
    assert result.oee is None


@pytest.mark.parametrize(
    "values",
    [
        {
            "scheduled_time_minutes": 10,
            "planned_downtime_minutes": 11,
            "unplanned_downtime_minutes": 0,
        },
        {
            "scheduled_time_minutes": 10,
            "planned_downtime_minutes": 4,
            "unplanned_downtime_minutes": 7,
        },
    ],
)
def test_invalid_downtime_values_are_rejected(values: dict[str, float]) -> None:
    with pytest.raises(ValidationError):
        ProductionKPIInput(
            **values,
            ideal_cycle_time_seconds=10,
            total_quantity=10,
            good_quantity=10,
            rejected_quantity=0,
        )
