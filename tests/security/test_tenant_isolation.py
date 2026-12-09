"""Integration tests for PostgreSQL tenant row-level security."""

from collections.abc import Iterator
from dataclasses import dataclass
from uuid import UUID, uuid4

import pytest
from sqlalchemy import create_engine, delete, select, text
from sqlalchemy.exc import DBAPIError
from sqlalchemy.orm import Session, sessionmaker

from src.config.settings import settings
from src.database.connection import SessionLocal, tenant_session
from src.database.models import Organization, ProductionLine


@dataclass(frozen=True)
class TenantData:
    organization_a_id: UUID
    organization_b_id: UUID
    production_line_a_id: UUID
    production_line_b_id: UUID


@pytest.fixture(scope="module")
def tenant_data() -> Iterator[TenantData]:
    """Create isolated tenant records using the migration role."""
    migration_engine = create_engine(settings.migration_database_url, pool_pre_ping=True)
    migration_session_factory = sessionmaker(bind=migration_engine)
    organization_a_id = uuid4()
    organization_b_id = uuid4()
    production_line_a_id = uuid4()
    production_line_b_id = uuid4()
    suffix = uuid4().hex

    try:
        with migration_session_factory.begin() as session:
            session.add_all(
                [
                    Organization(
                        id=organization_a_id,
                        name="RLS Tenant A",
                        slug=f"rls-test-a-{suffix}",
                    ),
                    Organization(
                        id=organization_b_id,
                        name="RLS Tenant B",
                        slug=f"rls-test-b-{suffix}",
                    ),
                    ProductionLine(
                        id=production_line_a_id,
                        organization_id=organization_a_id,
                        code=f"RLS-A-{suffix[:12]}",
                        name="RLS Test Line A",
                        status="active",
                    ),
                    ProductionLine(
                        id=production_line_b_id,
                        organization_id=organization_b_id,
                        code=f"RLS-B-{suffix[:12]}",
                        name="RLS Test Line B",
                        status="active",
                    ),
                ]
            )

        yield TenantData(
            organization_a_id=organization_a_id,
            organization_b_id=organization_b_id,
            production_line_a_id=production_line_a_id,
            production_line_b_id=production_line_b_id,
        )
    finally:
        with Session(migration_engine) as session:
            session.execute(
                delete(ProductionLine).where(
                    ProductionLine.organization_id.in_(
                        [organization_a_id, organization_b_id]
                    )
                )
            )
            session.execute(
                delete(Organization).where(
                    Organization.id.in_([organization_a_id, organization_b_id])
                )
            )
            session.commit()
        migration_engine.dispose()


@pytest.fixture(autouse=True)
def require_application_role() -> None:
    """Ensure the security assertions run as the non-owner application role."""
    with SessionLocal() as session:
        current_user, can_insert = session.execute(
            text(
                "SELECT current_user, "
                "has_table_privilege(current_user, 'production_lines', 'INSERT')"
            )
        ).one()

    assert current_user == "iih_app"
    assert can_insert


def _assert_rls_violation(error: DBAPIError) -> None:
    assert getattr(error.orig, "sqlstate", None) == "42501"
    message = str(error.orig).lower()
    assert "production_lines" in message
    assert any(
        phrase in message
        for phrase in ("row-level security", "row level security", "sécurité au niveau ligne")
    )


def test_unscoped_session_cannot_read_or_insert_production_lines(
    tenant_data: TenantData,
) -> None:
    with SessionLocal() as session:
        assert session.scalars(select(ProductionLine)).all() == []
        session.add(
            ProductionLine(
                organization_id=tenant_data.organization_a_id,
                code="RLS-UNSCOPED",
                name="Unscoped Insert",
                status="active",
            )
        )
        with pytest.raises(DBAPIError) as error:
            session.flush()
        session.rollback()

    _assert_rls_violation(error.value)


def test_tenant_session_only_reads_its_own_production_lines(
    tenant_data: TenantData,
) -> None:
    with tenant_session(tenant_data.organization_a_id) as session:
        visible_ids = set(session.scalars(select(ProductionLine.id)).all())

    assert visible_ids == {tenant_data.production_line_a_id}
    assert tenant_data.production_line_b_id not in visible_ids


def test_tenant_session_cannot_insert_for_another_organization(
    tenant_data: TenantData,
) -> None:
    with pytest.raises(DBAPIError) as error:
        with tenant_session(tenant_data.organization_a_id) as session:
            session.add(
                ProductionLine(
                    organization_id=tenant_data.organization_b_id,
                    code="RLS-CROSS-TENANT",
                    name="Cross-Tenant Insert",
                    status="active",
                )
            )
            session.flush()

    _assert_rls_violation(error.value)


def test_tenant_context_does_not_leak_to_a_new_session(
    tenant_data: TenantData,
) -> None:
    with tenant_session(tenant_data.organization_a_id) as session:
        assert session.scalars(select(ProductionLine.id)).all() == [
            tenant_data.production_line_a_id
        ]

    with SessionLocal() as session:
        assert session.scalars(select(ProductionLine)).all() == []
