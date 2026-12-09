"""Quality KPI helpers."""


def calculate_rejection_rate(
    total_quantity: int, rejected_quantity: int
) -> float | None:
    """Return rejected quantity as a percentage of total production."""
    if total_quantity < 0:
        raise ValueError("Total quantity cannot be negative.")
    if rejected_quantity < 0:
        raise ValueError("Rejected quantity cannot be negative.")
    if rejected_quantity > total_quantity:
        raise ValueError("Rejected quantity cannot exceed total quantity.")
    if total_quantity == 0:
        return None
    return rejected_quantity / total_quantity * 100
