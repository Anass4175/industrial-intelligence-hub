"""Transactional import services for production CSV and XLSX files."""

from dataclasses import dataclass
from datetime import datetime, timezone
from decimal import Decimal
from pathlib import Path
from typing import Any
from uuid import UUID

import pandas as pd
from sqlalchemy import delete, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from src.database.connection import tenant_session
from src.database.models import (
    ImportBatch,
    ImportError,
    ProductionLine,
    ProductionRecord,
    Product,
    Shift,
)
from src.ingestion.column_mapping import ColumnMappingError, apply_column_mapping
from src.ingestion.file_parser import parse_file
from src.ingestion.validation import (
    ValidationErrorDetail,
    ValidationReport,
    validate_production_data,
)


class DuplicateImportError(ValueError):
    """Raised when a non-cancelled batch already has the uploaded file hash."""


class ImportBatchNotFoundError(LookupError):
    """Raised when a batch is not visible to the requested organization."""


@dataclass(frozen=True)
class ImportResult:
    """Summary returned after persisting an import batch."""

    batch_id: UUID
    status: str
    total_rows: int
    accepted_rows: int
    rejected_rows: int
    errors: list[ValidationErrorDetail]


def _validation_report_for_mapping_error(
    dataframe: pd.DataFrame, error: ColumnMappingError
) -> ValidationReport:
    return ValidationReport(
        total_rows=len(dataframe),
        valid_rows=[],
        rejected_rows=dataframe.to_dict(orient="records"),
        errors=[
            ValidationErrorDetail(
                row_number=1,
                column_name=detail["column_name"],
                error_code=detail["error_code"],
                error_message=detail["error_message"],
            )
            for detail in error.errors
        ],
    )


def _get_existing_business_keys(
    session: Session,
    lines_by_id: dict[UUID, ProductionLine],
    products_by_id: dict[UUID, Product],
    shifts_by_id: dict[UUID, Shift],
) -> set[tuple[Any, str, str, str | None]]:
    records = session.scalars(select(ProductionRecord)).all()
    existing_keys = set()
    for record in records:
        line = lines_by_id.get(record.production_line_id)
        product = products_by_id.get(record.product_id)
        shift = shifts_by_id.get(record.shift_id) if record.shift_id is not None else None
        if line is None or product is None:
            continue
        existing_keys.add(
            (
                record.production_date,
                line.code,
                product.code,
                shift.code if shift is not None else None,
            )
        )
    return existing_keys


def _add_database_duplicate_errors(
    report: ValidationReport,
    existing_keys: set[tuple[Any, str, str, str | None]],
) -> ValidationReport:
    valid_rows: list[dict[str, Any]] = []
    rejected_rows = list(report.rejected_rows)
    errors = list(report.errors)

    row_numbers = report.valid_row_numbers or list(
        range(2, 2 + len(report.valid_rows))
    )
    valid_row_numbers = []
    for row, row_number in zip(report.valid_rows, row_numbers):
        key = (
            row["production_date"],
            row["production_line_code"],
            row["product_code"],
            row.get("shift_code"),
        )
        if key in existing_keys:
            rejected_rows.append(row)
            errors.append(
                ValidationErrorDetail(
                    row_number=row_number,
                    column_name=None,
                    error_code="E009",
                    error_message=(
                        "Un enregistrement existe déjà pour cette date, cette "
                        "ligne, ce produit et cette équipe."
                    ),
                )
            )
        else:
            valid_rows.append(row)
            valid_row_numbers.append(row_number)
            existing_keys.add(key)

    return ValidationReport(
        total_rows=report.total_rows,
        valid_rows=valid_rows,
        rejected_rows=rejected_rows,
        errors=errors,
        valid_row_numbers=valid_row_numbers,
    )


def _persist_errors(
    session: Session, batch_id: UUID, errors: list[ValidationErrorDetail]
) -> None:
    session.add_all(
        [
            ImportError(
                import_batch_id=batch_id,
                row_number=error.row_number or 1,
                column_name=error.column_name,
                error_code=error.error_code,
                error_message=error.error_message,
            )
            for error in errors
        ]
    )


def import_production_file(
    organization_id: UUID,
    uploaded_by: UUID,
    filename: str,
    file_bytes: bytes,
    mapping: dict[str, str],
    allow_partial: bool = False,
) -> ImportResult:
    """Validate and transactionally import a production file for one tenant."""
    parsed_file = parse_file(file_bytes, filename)
    try:
        mapped_dataframe = apply_column_mapping(parsed_file.dataframe, mapping)
        mapping_error = None
    except ColumnMappingError as error:
        mapped_dataframe = parsed_file.dataframe
        mapping_error = error

    try:
        with tenant_session(organization_id) as session:
            duplicate_batch = session.scalar(
                select(ImportBatch.id).where(
                    ImportBatch.organization_id == organization_id,
                    ImportBatch.file_hash == parsed_file.file_hash,
                    ImportBatch.status != "cancelled",
                )
            )
            if duplicate_batch is not None:
                raise DuplicateImportError(
                    "Ce fichier a déjà été importé pour cette organisation."
                )

            active_lines = session.scalars(
                select(ProductionLine).where(
                    ProductionLine.organization_id == organization_id,
                    ProductionLine.status == "active",
                )
            ).all()
            active_products = session.scalars(
                select(Product).where(
                    Product.organization_id == organization_id,
                    Product.status == "active",
                )
            ).all()
            active_shifts = session.scalars(
                select(Shift).where(Shift.organization_id == organization_id)
            ).all()
            all_lines = session.scalars(
                select(ProductionLine).where(
                    ProductionLine.organization_id == organization_id
                )
            ).all()
            all_products = session.scalars(
                select(Product).where(Product.organization_id == organization_id)
            ).all()
            lines_by_code = {line.code: line for line in active_lines}
            products_by_code = {product.code: product for product in active_products}
            shifts_by_code = {shift.code: shift for shift in active_shifts}

            if mapping_error is not None:
                report = _validation_report_for_mapping_error(
                    parsed_file.dataframe, mapping_error
                )
            else:
                report = validate_production_data(
                    mapped_dataframe,
                    authorized_production_line_codes=set(lines_by_code),
                    authorized_product_codes=set(products_by_code),
                )

            report = _add_database_duplicate_errors(
                report,
                _get_existing_business_keys(
                    session,
                    {line.id: line for line in all_lines},
                    {product.id: product for product in all_products},
                    {shift.id: shift for shift in active_shifts},
                ),
            )

            rejected_rows = len(report.rejected_rows)
            failed = rejected_rows > 0 and not allow_partial
            batch = ImportBatch(
                organization_id=organization_id,
                uploaded_by=uploaded_by,
                filename=Path(filename).name,
                file_hash=parsed_file.file_hash,
                import_type=Path(filename).suffix.lower().lstrip("."),
                status="failed" if failed else "completed",
                total_rows=report.total_rows,
                accepted_rows=0 if failed else len(report.valid_rows),
                rejected_rows=rejected_rows,
                completed_at=datetime.now(timezone.utc),
            )
            session.add(batch)
            session.flush()

            _persist_errors(session, batch.id, report.errors)
            if not failed:
                records = []
                for row in report.valid_rows:
                    line = lines_by_code[row["production_line_code"]]
                    product = products_by_code[row["product_code"]]
                    shift_code = row.get("shift_code")
                    shift = shifts_by_code.get(shift_code) if shift_code else None
                    records.append(
                        ProductionRecord(
                            organization_id=organization_id,
                            import_batch_id=batch.id,
                            production_line_id=line.id,
                            product_id=product.id,
                            shift_id=shift.id if shift is not None else None,
                            production_date=row["production_date"],
                            scheduled_time_minutes=Decimal(
                                str(row["scheduled_time_minutes"])
                            ),
                            planned_downtime_minutes=Decimal(
                                str(row["planned_downtime_minutes"])
                            ),
                            unplanned_downtime_minutes=Decimal(
                                str(row["unplanned_downtime_minutes"])
                            ),
                            total_quantity=row["total_quantity"],
                            good_quantity=row["good_quantity"],
                            rejected_quantity=row["rejected_quantity"],
                            ideal_cycle_time_seconds=Decimal(
                                str(row["ideal_cycle_time_seconds"])
                            ),
                        )
                    )
                session.add_all(records)

            result = ImportResult(
                batch_id=batch.id,
                status=batch.status,
                total_rows=report.total_rows,
                accepted_rows=batch.accepted_rows,
                rejected_rows=batch.rejected_rows,
                errors=report.errors,
            )
        return result
    except IntegrityError as error:
        constraint_name = getattr(getattr(error.orig, "diag", None), "constraint_name", None)
        if constraint_name == "uq_import_batches_organization_file_hash":
            raise DuplicateImportError(
                "Ce fichier a déjà été importé pour cette organisation."
            ) from error
        raise


def cancel_import_batch(organization_id: UUID, batch_id: UUID) -> None:
    """Delete a batch's production records and mark the batch cancelled."""
    with tenant_session(organization_id) as session:
        batch = session.scalar(
            select(ImportBatch).where(
                ImportBatch.id == batch_id,
                ImportBatch.organization_id == organization_id,
            )
        )
        if batch is None:
            raise ImportBatchNotFoundError(
                "Le lot d'import est introuvable pour cette organisation."
            )

        session.execute(
            delete(ProductionRecord).where(
                ProductionRecord.organization_id == organization_id,
                ProductionRecord.import_batch_id == batch_id,
            )
        )
        batch.status = "cancelled"


def list_import_batches(session: Session) -> list[ImportBatch]:
    """List batches visible in the tenant-scoped session."""
    return list(
        session.scalars(
            select(ImportBatch).order_by(ImportBatch.uploaded_at.desc())
        ).all()
    )


def get_batch_errors(session: Session, batch_id: UUID) -> list[ImportError]:
    """List errors visible for a batch in the tenant-scoped session."""
    return list(
        session.scalars(
            select(ImportError)
            .join(ImportBatch, ImportBatch.id == ImportError.import_batch_id)
            .where(ImportBatch.id == batch_id)
            .order_by(ImportError.row_number, ImportError.id)
        ).all()
    )
