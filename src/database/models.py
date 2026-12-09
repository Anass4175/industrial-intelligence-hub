"""V1 SQLAlchemy models for the Industrial Intelligence Hub."""

import uuid
from datetime import date, datetime, time, timezone
from decimal import Decimal

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Date,
    DateTime,
    ForeignKey,
    ForeignKeyConstraint,
    Index,
    Integer,
    Numeric,
    String,
    Text,
    Time,
    UniqueConstraint,
    Uuid,
    func,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column

from src.database.connection import Base


def _utc_now() -> datetime:
    """Return the current UTC time as a timezone-aware datetime."""
    return datetime.now(timezone.utc)


class Organization(Base):
    """A tenant organization."""

    __tablename__ = "organizations"

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    name: Mapped[str] = mapped_column(String(150), nullable=False)
    slug: Mapped[str] = mapped_column(String(100), nullable=False, unique=True)
    industry_type: Mapped[str | None] = mapped_column(String, nullable=True)
    country: Mapped[str | None] = mapped_column(String, nullable=True)
    timezone: Mapped[str] = mapped_column(
        String(64), nullable=False, default="UTC", server_default=text("'UTC'")
    )
    status: Mapped[str] = mapped_column(
        String(20), nullable=False, default="active", server_default=text("'active'")
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utc_now, server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=_utc_now,
        onupdate=_utc_now,
        server_default=func.now(),
    )


class User(Base):
    """A user who can belong to one or more organizations."""

    __tablename__ = "users"

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    email: Mapped[str] = mapped_column(String(255), nullable=False, unique=True)
    full_name: Mapped[str] = mapped_column(String(150), nullable=False)
    auth_provider_id: Mapped[str | None] = mapped_column(
        String(255), nullable=True, unique=True
    )
    status: Mapped[str] = mapped_column(
        String(20), nullable=False, default="active", server_default=text("'active'")
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utc_now, server_default=func.now()
    )


class Membership(Base):
    """A user's role and status within an organization."""

    __tablename__ = "memberships"
    __table_args__ = (
        UniqueConstraint(
            "organization_id", "user_id", name="uq_memberships_organization_user"
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    organization_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("organizations.id"), nullable=False
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("users.id"), nullable=False
    )
    role: Mapped[str] = mapped_column(String(30), nullable=False)
    status: Mapped[str] = mapped_column(String(20), nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utc_now, server_default=func.now()
    )


class ProductionLine(Base):
    """A production line belonging to an organization."""

    __tablename__ = "production_lines"
    __table_args__ = (
        UniqueConstraint(
            "organization_id", "code", name="uq_production_lines_organization_code"
        ),
        UniqueConstraint(
            "organization_id", "id", name="uq_production_lines_organization_id"
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    organization_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("organizations.id"), nullable=False
    )
    code: Mapped[str] = mapped_column(String(50), nullable=False)
    name: Mapped[str] = mapped_column(String(150), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    status: Mapped[str] = mapped_column(String(20), nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utc_now, server_default=func.now()
    )


class Product(Base):
    """A product manufactured by an organization."""

    __tablename__ = "products"
    __table_args__ = (
        UniqueConstraint("organization_id", "code", name="uq_products_organization_code"),
        UniqueConstraint("organization_id", "id", name="uq_products_organization_id"),
        CheckConstraint(
            "ideal_cycle_time_seconds > 0",
            name="ck_products_ideal_cycle_time_positive",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    organization_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("organizations.id"), nullable=False
    )
    code: Mapped[str] = mapped_column(String(80), nullable=False)
    name: Mapped[str] = mapped_column(String(150), nullable=False)
    unit_of_measure: Mapped[str] = mapped_column(String(20), nullable=False)
    ideal_cycle_time_seconds: Mapped[Decimal] = mapped_column(
        Numeric(12, 4), nullable=False
    )
    status: Mapped[str] = mapped_column(String(20), nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utc_now, server_default=func.now()
    )


class Shift(Base):
    """A named working shift belonging to an organization."""

    __tablename__ = "shifts"
    __table_args__ = (
        UniqueConstraint("organization_id", "code", name="uq_shifts_organization_code"),
        UniqueConstraint("organization_id", "id", name="uq_shifts_organization_id"),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    organization_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("organizations.id"), nullable=False
    )
    code: Mapped[str] = mapped_column(String(30), nullable=False)
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    start_time: Mapped[time | None] = mapped_column(Time, nullable=True)
    end_time: Mapped[time | None] = mapped_column(Time, nullable=True)


class ImportBatch(Base):
    """A file import batch uploaded for an organization."""

    __tablename__ = "import_batches"
    __table_args__ = (
        Index(
            "uq_import_batches_organization_file_hash",
            "organization_id",
            "file_hash",
            unique=True,
            postgresql_where=text("status <> 'cancelled'"),
        ),
        UniqueConstraint(
            "organization_id", "id", name="uq_import_batches_organization_id"
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    organization_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("organizations.id"), nullable=False
    )
    uploaded_by: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("users.id"), nullable=False
    )
    filename: Mapped[str] = mapped_column(String(255), nullable=False)
    file_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    import_type: Mapped[str] = mapped_column(String(30), nullable=False)
    status: Mapped[str] = mapped_column(String(30), nullable=False)
    total_rows: Mapped[int] = mapped_column(Integer, nullable=False)
    accepted_rows: Mapped[int] = mapped_column(Integer, nullable=False)
    rejected_rows: Mapped[int] = mapped_column(Integer, nullable=False)
    uploaded_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utc_now, server_default=func.now()
    )
    completed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )


class ProductionRecord(Base):
    """Aggregated production data for a line, product, and date."""

    __tablename__ = "production_records"
    __table_args__ = (
        ForeignKeyConstraint(
            ["organization_id", "production_line_id"],
            ["production_lines.organization_id", "production_lines.id"],
            name="fk_production_records_organization_production_line",
        ),
        ForeignKeyConstraint(
            ["organization_id", "product_id"],
            ["products.organization_id", "products.id"],
            name="fk_production_records_organization_product",
        ),
        ForeignKeyConstraint(
            ["organization_id", "shift_id"],
            ["shifts.organization_id", "shifts.id"],
            name="fk_production_records_organization_shift",
        ),
        ForeignKeyConstraint(
            ["organization_id", "import_batch_id"],
            ["import_batches.organization_id", "import_batches.id"],
            name="fk_production_records_organization_import_batch",
        ),
        UniqueConstraint(
            "organization_id", "id", name="uq_production_records_organization_id"
        ),
        CheckConstraint(
            "scheduled_time_minutes >= 0",
            name="ck_production_records_scheduled_time_nonnegative",
        ),
        CheckConstraint(
            "planned_downtime_minutes >= 0",
            name="ck_production_records_planned_downtime_nonnegative",
        ),
        CheckConstraint(
            "unplanned_downtime_minutes >= 0",
            name="ck_production_records_unplanned_downtime_nonnegative",
        ),
        CheckConstraint(
            "total_quantity >= 0",
            name="ck_production_records_total_quantity_nonnegative",
        ),
        CheckConstraint(
            "good_quantity >= 0",
            name="ck_production_records_good_quantity_nonnegative",
        ),
        CheckConstraint(
            "rejected_quantity >= 0",
            name="ck_production_records_rejected_quantity_nonnegative",
        ),
        CheckConstraint(
            "good_quantity + rejected_quantity <= total_quantity",
            name="ck_production_records_quantities_within_total",
        ),
        CheckConstraint(
            "ideal_cycle_time_seconds > 0",
            name="ck_production_records_ideal_cycle_time_positive",
        ),
        Index(
            "ix_production_records_organization_production_date",
            "organization_id",
            "production_date",
        ),
        Index(
            "ix_production_records_organization_line_date",
            "organization_id",
            "production_line_id",
            "production_date",
        ),
        Index(
            "ix_production_records_organization_product",
            "organization_id",
            "product_id",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    organization_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("organizations.id"), nullable=False
    )
    import_batch_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True), nullable=True
    )
    production_line_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    product_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    shift_id: Mapped[uuid.UUID | None] = mapped_column(Uuid(as_uuid=True), nullable=True)
    production_date: Mapped[date] = mapped_column(Date, nullable=False)
    scheduled_time_minutes: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    planned_downtime_minutes: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    unplanned_downtime_minutes: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    total_quantity: Mapped[int] = mapped_column(Integer, nullable=False)
    good_quantity: Mapped[int] = mapped_column(Integer, nullable=False)
    rejected_quantity: Mapped[int] = mapped_column(Integer, nullable=False)
    ideal_cycle_time_seconds: Mapped[Decimal] = mapped_column(
        Numeric(12, 4), nullable=False
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utc_now, server_default=func.now()
    )


class DowntimeEvent(Base):
    """A planned or unplanned downtime event for a production record."""

    __tablename__ = "downtime_events"
    __table_args__ = (
        ForeignKeyConstraint(
            ["organization_id", "production_record_id"],
            ["production_records.organization_id", "production_records.id"],
            name="fk_downtime_events_organization_production_record",
            ondelete="CASCADE",
        ),
        CheckConstraint(
            "duration_minutes >= 0", name="ck_downtime_events_duration_nonnegative"
        ),
        CheckConstraint(
            "end_time >= start_time", name="ck_downtime_events_end_after_start"
        ),
        Index(
            "ix_downtime_events_organization_production_record",
            "organization_id",
            "production_record_id",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    organization_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("organizations.id"), nullable=False
    )
    production_record_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), nullable=False
    )
    downtime_category: Mapped[str] = mapped_column(String(80), nullable=False)
    is_planned: Mapped[bool] = mapped_column(Boolean, nullable=False)
    start_time: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    end_time: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    duration_minutes: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utc_now, server_default=func.now()
    )


class QualityRecord(Base):
    """A quality defect record for a production record."""

    __tablename__ = "quality_records"
    __table_args__ = (
        ForeignKeyConstraint(
            ["organization_id", "production_record_id"],
            ["production_records.organization_id", "production_records.id"],
            name="fk_quality_records_organization_production_record",
            ondelete="CASCADE",
        ),
        CheckConstraint(
            "defect_quantity >= 0", name="ck_quality_records_defect_quantity_nonnegative"
        ),
        Index(
            "ix_quality_records_organization_production_record",
            "organization_id",
            "production_record_id",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    organization_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("organizations.id"), nullable=False
    )
    production_record_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), nullable=False
    )
    defect_type: Mapped[str] = mapped_column(String(100), nullable=False)
    defect_quantity: Mapped[int] = mapped_column(Integer, nullable=False)
    inspection_date: Mapped[date] = mapped_column(Date, nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)


class ImportError(Base):
    """A row validation error associated with an import batch."""

    __tablename__ = "import_errors"

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    import_batch_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("import_batches.id", ondelete="CASCADE"),
        nullable=False,
    )
    row_number: Mapped[int] = mapped_column(Integer, nullable=False)
    column_name: Mapped[str | None] = mapped_column(String(100), nullable=True)
    error_code: Mapped[str] = mapped_column(String(50), nullable=False)
    error_message: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utc_now, server_default=func.now()
    )
