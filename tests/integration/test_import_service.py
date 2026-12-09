"""PostgreSQL integration tests for transactional production imports."""

from dataclasses import dataclass
from io import BytesIO
from collections.abc import Iterator
from uuid import UUID, uuid4

import pytest
from openpyxl import Workbook
from sqlalchemy import create_engine, delete, select
from sqlalchemy.orm import Session

from src.config.settings import settings
from src.database.connection import tenant_session
from src.database.models import (
    ImportBatch,
    Organization,
    ProductionLine,
    ProductionRecord,
    Product,
    Shift,
    User,
)
from src.ingestion.import_service import (
    DuplicateImportError,
    cancel_import_batch,
    get_batch_errors,
    import_production_file,
    list_import_batches,
)


@dataclass(frozen=True)
class ImportTenant:
    organization_id: UUID
    user_id: UUID
    line_code: str
    product_code: str
    shift_code: str


@dataclass(frozen=True)
class ImportTestData:
    tenant_a: ImportTenant
    tenant_b: ImportTenant


@pytest.fixture
def import_test_data() -> Iterator[ImportTestData]:
    """Create isolated tenants and active production references for each test."""
    engine = create_engine(settings.migration_database_url, pool_pre_ping=True)
    suffix = uuid4().hex
    tenants: list[ImportTenant] = []
    organization_ids: list[UUID] = []
    user_ids: list[UUID] = []

    try:
        with Session(engine) as session, session.begin():
            for tenant_name in ("a", "b"):
                organization_id = uuid4()
                user_id = uuid4()
                line_code = f"LINE-{tenant_name.upper()}-{suffix[:8]}"
                product_code = f"PRODUCT-{tenant_name.upper()}-{suffix[:8]}"
                shift_code = f"SHIFT-{tenant_name.upper()}-{suffix[:8]}"
                session.add(
                    Organization(
                        id=organization_id,
                        name=f"Import Test {tenant_name.upper()}",
                        slug=f"import-test-{tenant_name}-{suffix}",
                    )
                )
                session.add(
                    User(
                        id=user_id,
                        email=f"import-{tenant_name}-{suffix}@test.local",
                        full_name=f"Import Test User {tenant_name.upper()}",
                    )
                )
                session.add(
                    ProductionLine(
                        organization_id=organization_id,
                        code=line_code,
                        name=f"Test Line {tenant_name.upper()}",
                        status="active",
                    )
                )
                session.add(
                    Product(
                        organization_id=organization_id,
                        code=product_code,
                        name=f"Test Product {tenant_name.upper()}",
                        unit_of_measure="piece",
                        ideal_cycle_time_seconds=5,
                        status="active",
                    )
                )
                session.add(
                    Shift(
                        organization_id=organization_id,
                        code=shift_code,
                        name=f"Test Shift {tenant_name.upper()}",
                    )
                )
                organization_ids.append(organization_id)
                user_ids.append(user_id)
                tenants.append(
                    ImportTenant(
                        organization_id=organization_id,
                        user_id=user_id,
                        line_code=line_code,
                        product_code=product_code,
                        shift_code=shift_code,
                    )
                )
    except Exception:
        engine.dispose()
        raise

    yield_data = ImportTestData(tenant_a=tenants[0], tenant_b=tenants[1])
    try:
        yield yield_data
    finally:
        with Session(engine) as session, session.begin():
            session.execute(
                delete(ProductionRecord).where(
                    ProductionRecord.organization_id.in_(organization_ids)
                )
            )
            session.execute(
                delete(ImportBatch).where(
                    ImportBatch.organization_id.in_(organization_ids)
                )
            )
            session.execute(
                delete(ProductionLine).where(
                    ProductionLine.organization_id.in_(organization_ids)
                )
            )
            session.execute(
                delete(Product).where(Product.organization_id.in_(organization_ids))
            )
            session.execute(
                delete(Shift).where(Shift.organization_id.in_(organization_ids))
            )
            session.execute(
                delete(Organization).where(Organization.id.in_(organization_ids))
            )
            session.execute(delete(User).where(User.id.in_(user_ids)))
        engine.dispose()


def _csv_bytes(tenant: ImportTenant, *, date: str = "2026-01-15") -> bytes:
    return (
        "production_date,production_line_code,product_code,"
        "scheduled_time_minutes,planned_downtime_minutes,"
        "unplanned_downtime_minutes,total_quantity,good_quantity,"
        "rejected_quantity,ideal_cycle_time_seconds,shift_code\n"
        f"{date},{tenant.line_code},{tenant.product_code},480,30,15,"
        f"1000,980,20,5,{tenant.shift_code}\n"
    ).encode("utf-8")


def _xlsx_bytes(tenant: ImportTenant) -> bytes:
    workbook = Workbook()
    worksheet = workbook.active
    worksheet.append(
        [
            "production_date",
            "production_line_code",
            "product_code",
            "scheduled_time_minutes",
            "planned_downtime_minutes",
            "unplanned_downtime_minutes",
            "total_quantity",
            "good_quantity",
            "rejected_quantity",
            "ideal_cycle_time_seconds",
            "shift_code",
        ]
    )
    worksheet.append(
        [
            "2026-01-16",
            tenant.line_code,
            tenant.product_code,
            480,
            30,
            15,
            1000,
            980,
            20,
            5,
            tenant.shift_code,
        ]
    )
    output = BytesIO()
    workbook.save(output)
    return output.getvalue()


def _import(
    tenant: ImportTenant,
    filename: str,
    file_bytes: bytes,
    *,
    allow_partial: bool = False,
):
    return import_production_file(
        organization_id=tenant.organization_id,
        uploaded_by=tenant.user_id,
        filename=filename,
        file_bytes=file_bytes,
        mapping={},
        allow_partial=allow_partial,
    )


def test_valid_csv_and_xlsx_imports_link_production_records(
    import_test_data: ImportTestData,
) -> None:
    tenant = import_test_data.tenant_a
    csv_result = _import(tenant, "production.csv", _csv_bytes(tenant))
    xlsx_result = _import(tenant, "production.xlsx", _xlsx_bytes(tenant))

    assert csv_result.status == "completed"
    assert csv_result.accepted_rows == 1
    assert csv_result.rejected_rows == 0
    assert xlsx_result.status == "completed"
    assert xlsx_result.accepted_rows == 1

    with tenant_session(tenant.organization_id) as session:
        batch_statuses = {
            batch.id: batch.status for batch in list_import_batches(session)
        }
        record_batch_ids = session.scalars(
            select(ProductionRecord.import_batch_id).where(
                ProductionRecord.import_batch_id.in_(
                    [csv_result.batch_id, xlsx_result.batch_id]
                )
            )
        ).all()

    assert batch_statuses[csv_result.batch_id] == "completed"
    assert batch_statuses[xlsx_result.batch_id] == "completed"
    assert set(record_batch_ids) == {
        csv_result.batch_id,
        xlsx_result.batch_id,
    }


def test_reimport_of_same_file_hash_is_rejected(
    import_test_data: ImportTestData,
) -> None:
    tenant = import_test_data.tenant_a
    file_bytes = _csv_bytes(tenant)
    _import(tenant, "production.csv", file_bytes)

    with pytest.raises(DuplicateImportError, match="déjà été importé"):
        _import(tenant, "production.csv", file_bytes)


def test_strict_import_records_errors_without_inserting_records(
    import_test_data: ImportTestData,
) -> None:
    tenant = import_test_data.tenant_a
    content = _csv_bytes(tenant).decode("utf-8")
    invalid_content = content.replace(tenant.line_code, "UNKNOWN-LINE")
    result = _import(
        tenant,
        "invalid.csv",
        invalid_content.encode("utf-8"),
        allow_partial=False,
    )

    assert result.status == "failed"
    assert result.accepted_rows == 0
    assert result.rejected_rows == 1
    assert any(error.error_code == "E005" for error in result.errors)
    with tenant_session(tenant.organization_id) as session:
        records = session.scalars(
            select(ProductionRecord).where(
                ProductionRecord.import_batch_id == result.batch_id
            )
        ).all()
        errors = get_batch_errors(session, result.batch_id)
        error_codes = [error.error_code for error in errors]

    assert records == []
    assert len(errors) == 1
    assert error_codes == ["E005"]


def test_business_duplicate_in_database_is_rejected(
    import_test_data: ImportTestData,
) -> None:
    tenant = import_test_data.tenant_a
    first_bytes = _csv_bytes(tenant, date="2026-01-15")
    first_result = _import(tenant, "first.csv", first_bytes)
    second_row = _csv_bytes(tenant, date="2026-01-15").splitlines()[1]
    invalid_row = _csv_bytes(tenant, date="2026-01-16").splitlines()[1].replace(
        tenant.line_code.encode(), b"UNKNOWN-LINE"
    )
    different_bytes = b"\n".join(
        [first_bytes.splitlines()[0], invalid_row, second_row, b""]
    )
    second_result = _import(tenant, "second.csv", different_bytes)

    assert first_result.status == "completed"
    assert second_result.status == "failed"
    assert second_result.accepted_rows == 0
    duplicate_error = next(
        error for error in second_result.errors if error.error_code == "E009"
    )
    assert duplicate_error.row_number == 3
    with tenant_session(tenant.organization_id) as session:
        records = session.scalars(
            select(ProductionRecord.import_batch_id).where(
                ProductionRecord.organization_id == tenant.organization_id
            )
        ).all()

    assert len(records) == 1
    assert records[0] == first_result.batch_id


def test_cancelling_batch_deletes_records_and_updates_status(
    import_test_data: ImportTestData,
) -> None:
    tenant = import_test_data.tenant_a
    file_bytes = _csv_bytes(tenant)
    result = _import(tenant, "cancel.csv", file_bytes)

    cancel_import_batch(tenant.organization_id, result.batch_id)

    with tenant_session(tenant.organization_id) as session:
        batch = session.get(ImportBatch, result.batch_id)
        batch_status = batch.status if batch is not None else None
        records = session.scalars(
            select(ProductionRecord.id).where(
                ProductionRecord.import_batch_id == result.batch_id
            )
        ).all()

    assert batch is not None
    assert batch_status == "cancelled"
    assert records == []

    reimported = _import(tenant, "cancel.csv", file_bytes)
    assert reimported.status == "completed"
    assert reimported.batch_id != result.batch_id


def test_batches_and_errors_are_isolated_between_tenants(
    import_test_data: ImportTestData,
) -> None:
    tenant_a = import_test_data.tenant_a
    tenant_b = import_test_data.tenant_b
    invalid_content = _csv_bytes(tenant_a).decode("utf-8").replace(
        tenant_a.product_code, "UNKNOWN-PRODUCT"
    )
    result = _import(
        tenant_a,
        "tenant-a-invalid.csv",
        invalid_content.encode("utf-8"),
    )
    assert result.status == "failed"

    with tenant_session(tenant_a.organization_id) as session:
        visible_batches_a = list_import_batches(session)
        visible_errors_a = get_batch_errors(session, result.batch_id)
        visible_batch_ids_a = {batch.id for batch in visible_batches_a}
        visible_error_codes_a = [error.error_code for error in visible_errors_a]
    with tenant_session(tenant_b.organization_id) as session:
        visible_batches_b = list_import_batches(session)
        visible_errors_b = get_batch_errors(session, result.batch_id)
        visible_batch_ids_b = {batch.id for batch in visible_batches_b}
        visible_error_codes_b = [error.error_code for error in visible_errors_b]

    assert result.batch_id in visible_batch_ids_a
    assert visible_error_codes_a
    assert result.batch_id not in visible_batch_ids_b
    assert visible_error_codes_b == []
