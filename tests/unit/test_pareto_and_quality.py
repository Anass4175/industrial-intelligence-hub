"""Unit tests for rejection-rate and Pareto analytics."""

import pytest

from src.analytics.pareto import compute_pareto
from src.kpi_engine.quality import calculate_rejection_rate


def test_rejection_rate_for_normal_production() -> None:
    assert calculate_rejection_rate(100, 5) == 5.0


def test_rejection_rate_is_undefined_for_zero_production() -> None:
    assert calculate_rejection_rate(0, 0) is None


@pytest.mark.parametrize(
    ("total_quantity", "rejected_quantity"),
    [(-1, 0), (10, -1), (10, 11)],
)
def test_rejection_rate_rejects_inconsistent_quantities(
    total_quantity: int, rejected_quantity: int
) -> None:
    with pytest.raises(ValueError):
        calculate_rejection_rate(total_quantity, rejected_quantity)


def test_pareto_sorts_values_and_accumulates_to_100_percent() -> None:
    result = compute_pareto(
        {"minor": 10.0, "major": 30.0, "moderate": 20.0}
    )

    assert [item.category for item in result] == ["major", "moderate", "minor"]
    assert [item.share_pct for item in result] == pytest.approx(
        [50.0, 33.3333333333, 16.6666666667]
    )
    assert [item.cumulative_pct for item in result] == pytest.approx(
        [50.0, 83.3333333333, 100.0]
    )
    assert result[-1].cumulative_pct == 100.0


def test_pareto_handles_empty_input() -> None:
    assert compute_pareto({}) == []


def test_pareto_handles_zero_total() -> None:
    result = compute_pareto({"first": 0.0, "second": 0.0})

    assert [item.share_pct for item in result] == [0.0, 0.0]
    assert [item.cumulative_pct for item in result] == [0.0, 0.0]
