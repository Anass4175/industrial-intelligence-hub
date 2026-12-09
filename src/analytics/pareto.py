"""Pareto analysis for categorized numeric values."""

from pydantic import BaseModel


class ParetoItem(BaseModel):
    """A category's value and contribution to a Pareto distribution."""

    category: str
    value: float
    share_pct: float
    cumulative_pct: float


def compute_pareto(items: dict[str, float]) -> list[ParetoItem]:
    """Sort values descending and calculate their share and cumulative share."""
    sorted_items = sorted(items.items(), key=lambda item: item[1], reverse=True)
    total = sum(value for _, value in sorted_items)
    if total == 0:
        return [
            ParetoItem(
                category=category,
                value=value,
                share_pct=0.0,
                cumulative_pct=0.0,
            )
            for category, value in sorted_items
        ]

    cumulative_value = 0.0
    pareto_items = []
    for index, (category, value) in enumerate(sorted_items):
        cumulative_value += value
        cumulative_pct = cumulative_value / total * 100
        if index == len(sorted_items) - 1:
            cumulative_pct = 100.0
        pareto_items.append(
            ParetoItem(
                category=category,
                value=value,
                share_pct=value / total * 100,
                cumulative_pct=cumulative_pct,
            )
        )
    return pareto_items
