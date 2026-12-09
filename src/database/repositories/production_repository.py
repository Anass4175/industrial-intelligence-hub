"""Tenant-filtered queries for production records and related data."""

from datetime import date
from uuid import UUID

from sqlalchemy import and_, select
from sqlalchemy.orm import Session

from src.database.models import (
    DowntimeEvent,
    Product,
    ProductionLine,
    ProductionRecord,
    QualityRecord,
    Shift,
)
from src.kpi_engine import ProductionKPIInput


def get_production_records(
    session: Session,
    start_date: date | None = None,
    end_date: date | None = None,
    production_line_id: UUID | None = None,
    product_id: UUID | None = None,
    shift_id: UUID | None = None,
) -> list[ProductionRecord]:
    """Fetch tenant-visible production records with optional filters."""
    statement = select(ProductionRecord)
    if start_date is not None:
        statement = statement.where(ProductionRecord.production_date >= start_date)
    if end_date is not None:
        statement = statement.where(ProductionRecord.production_date <= end_date)
    if production_line_id is not None:
        statement = statement.where(
            ProductionRecord.production_line_id == production_line_id
        )
    if product_id is not None:
        statement = statement.where(ProductionRecord.product_id == product_id)
    if shift_id is not None:
        statement = statement.where(ProductionRecord.shift_id == shift_id)

    statement = statement.order_by(ProductionRecord.production_date)
    return list(session.scalars(statement).all())


def get_production_lines(session: Session) -> list[ProductionLine]:
    """Fetch production lines visible in the tenant-scoped session."""
    statement = select(ProductionLine).order_by(ProductionLine.code)
    return list(session.scalars(statement).all())


def get_products(session: Session) -> list[Product]:
    """Fetch products visible in the tenant-scoped session."""
    statement = select(Product).order_by(Product.code)
    return list(session.scalars(statement).all())


def get_shifts(session: Session) -> list[Shift]:
    """Fetch shifts visible in the tenant-scoped session."""
    statement = select(Shift).order_by(Shift.code)
    return list(session.scalars(statement).all())


def get_downtime_events(
    session: Session,
    start_date: date | None = None,
    end_date: date | None = None,
    production_line_id: UUID | None = None,
    include_planned: bool = True,
) -> list[DowntimeEvent]:
    """Fetch tenant-visible downtime, filtered by its production record."""
    statement = select(DowntimeEvent).join(
        ProductionRecord,
        and_(
            DowntimeEvent.organization_id == ProductionRecord.organization_id,
            DowntimeEvent.production_record_id == ProductionRecord.id,
        ),
    )
    if start_date is not None:
        statement = statement.where(ProductionRecord.production_date >= start_date)
    if end_date is not None:
        statement = statement.where(ProductionRecord.production_date <= end_date)
    if production_line_id is not None:
        statement = statement.where(
            ProductionRecord.production_line_id == production_line_id
        )
    if not include_planned:
        statement = statement.where(DowntimeEvent.is_planned.is_(False))

    statement = statement.order_by(
        ProductionRecord.production_date, DowntimeEvent.start_time
    )
    return list(session.scalars(statement).all())


def get_quality_records(
    session: Session,
    start_date: date | None = None,
    end_date: date | None = None,
    production_line_id: UUID | None = None,
) -> list[QualityRecord]:
    """Fetch tenant-visible quality records filtered by production date and line."""
    statement = select(QualityRecord).join(
        ProductionRecord,
        and_(
            QualityRecord.organization_id == ProductionRecord.organization_id,
            QualityRecord.production_record_id == ProductionRecord.id,
        ),
    )
    if start_date is not None:
        statement = statement.where(ProductionRecord.production_date >= start_date)
    if end_date is not None:
        statement = statement.where(ProductionRecord.production_date <= end_date)
    if production_line_id is not None:
        statement = statement.where(
            ProductionRecord.production_line_id == production_line_id
        )

    statement = statement.order_by(
        ProductionRecord.production_date, QualityRecord.inspection_date
    )
    return list(session.scalars(statement).all())


def to_kpi_inputs(records: list[ProductionRecord]) -> list[ProductionKPIInput]:
    """Convert database production records into validated KPI inputs."""
    return [
        ProductionKPIInput(
            scheduled_time_minutes=float(record.scheduled_time_minutes),
            planned_downtime_minutes=float(record.planned_downtime_minutes),
            unplanned_downtime_minutes=float(record.unplanned_downtime_minutes),
            ideal_cycle_time_seconds=float(record.ideal_cycle_time_seconds),
            total_quantity=record.total_quantity,
            good_quantity=record.good_quantity,
            rejected_quantity=record.rejected_quantity,
        )
        for record in records
    ]
