"""Production KPI input validation and single-record calculations."""

from pydantic import BaseModel, Field, model_validator


class ProductionKPIInput(BaseModel):
    """Validated production data used to calculate KPIs."""

    scheduled_time_minutes: float = Field(ge=0)
    planned_downtime_minutes: float = Field(ge=0)
    unplanned_downtime_minutes: float = Field(ge=0)
    ideal_cycle_time_seconds: float = Field(gt=0)
    total_quantity: int = Field(ge=0)
    good_quantity: int = Field(ge=0)
    rejected_quantity: int = Field(ge=0)

    @model_validator(mode="after")
    def validate_reconciliation(self) -> "ProductionKPIInput":
        """Reject downtime and quantity values that exceed their totals."""
        if self.planned_downtime_minutes > self.scheduled_time_minutes:
            raise ValueError("Planned downtime cannot exceed scheduled time.")

        available_time = (
            self.scheduled_time_minutes - self.planned_downtime_minutes
        )
        if self.unplanned_downtime_minutes > available_time:
            raise ValueError(
                "Unplanned downtime cannot exceed time remaining after planned downtime."
            )

        if self.good_quantity + self.rejected_quantity > self.total_quantity:
            raise ValueError(
                "Good and rejected quantities cannot exceed total quantity."
            )
        return self


class KPIResult(BaseModel):
    """Intermediate production measures and resulting percentage KPIs."""

    planned_production_time_minutes: float
    operating_time_minutes: float
    ideal_production_time_minutes: float
    total_quantity: int
    good_quantity: int
    rejected_quantity: int
    availability: float | None
    performance: float | None
    quality_rate: float | None
    oee: float | None
    warnings: list[str] = Field(default_factory=list)


def _result_from_totals(
    *,
    planned_production_time_minutes: float,
    operating_time_minutes: float,
    ideal_production_time_minutes: float,
    total_quantity: int,
    good_quantity: int,
    rejected_quantity: int,
) -> KPIResult:
    """Calculate percentage KPIs from already aggregated quantities and times."""
    availability = (
        operating_time_minutes / planned_production_time_minutes * 100
        if planned_production_time_minutes > 0
        else None
    )
    performance = (
        ideal_production_time_minutes / operating_time_minutes * 100
        if operating_time_minutes > 0
        else None
    )
    quality_rate = (
        good_quantity / total_quantity * 100 if total_quantity > 0 else None
    )
    oee = (
        availability / 100 * performance / 100 * quality_rate / 100 * 100
        if availability is not None
        and performance is not None
        and quality_rate is not None
        else None
    )
    warnings = ["PERFORMANCE_ABOVE_100"] if performance is not None and performance > 100 else []

    return KPIResult(
        planned_production_time_minutes=planned_production_time_minutes,
        operating_time_minutes=operating_time_minutes,
        ideal_production_time_minutes=ideal_production_time_minutes,
        total_quantity=total_quantity,
        good_quantity=good_quantity,
        rejected_quantity=rejected_quantity,
        availability=availability,
        performance=performance,
        quality_rate=quality_rate,
        oee=oee,
        warnings=warnings,
    )


def calculate_production_kpis(data: ProductionKPIInput) -> KPIResult:
    """Calculate availability, performance, quality, and OEE for one record."""
    planned_production_time = (
        data.scheduled_time_minutes - data.planned_downtime_minutes
    )
    operating_time = (
        planned_production_time - data.unplanned_downtime_minutes
    )
    ideal_production_time = (
        data.ideal_cycle_time_seconds * data.total_quantity / 60.0
    )

    return _result_from_totals(
        planned_production_time_minutes=planned_production_time,
        operating_time_minutes=operating_time,
        ideal_production_time_minutes=ideal_production_time,
        total_quantity=data.total_quantity,
        good_quantity=data.good_quantity,
        rejected_quantity=data.rejected_quantity,
    )
