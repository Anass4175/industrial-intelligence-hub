"""Integration tests for the development data seed."""

from uuid import UUID

import pytest
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session

from database.seed.dev_seed import seed_development_data
from src.config.settings import settings
from src.database.connection import tenant_session
from src.database.models import (
    DowntimeEvent,
    Organization,
    ProductionLine,
    ProductionRecord,
    Product,
    QualityRecord,
    Shift,
)


def _organization_ids() -> dict[str, UUID]:
    engine = create_engine(settings.migration_database_url, pool_pre_ping=True)
    try:
        with Session(engine) as session:
            return dict(
                session.execute(
                    select(Organization.slug, Organization.id).where(
                        Organization.slug.in_(
                            ("atlas-cablage", "maghreb-plasturgie")
                        )
                    )
                ).all()
            )
    finally:
        engine.dispose()


def test_seed_development_data_is_idempotent() -> None:
    seed_development_data()
    second_run = seed_development_data()

    assert second_run
    assert all(counts["created"] == 0 for counts in second_run.values())
    assert all(counts["already_present"] > 0 for counts in second_run.values())


def test_seeded_data_is_isolated_by_tenant() -> None:
    seed_development_data()
    organization_ids = _organization_ids()

    assert set(organization_ids) == {"atlas-cablage", "maghreb-plasturgie"}
    visible_line_ids: dict[str, set[UUID]] = {}
    for slug, organization_id in organization_ids.items():
        with tenant_session(organization_id) as session:
            line_ids = session.scalars(select(ProductionLine.id)).all()
            tenant_ids_by_table = (
                session.scalars(select(ProductionLine.organization_id)).all(),
                session.scalars(select(Product.organization_id)).all(),
                session.scalars(select(Shift.organization_id)).all(),
                session.scalars(select(ProductionRecord.organization_id)).all(),
                session.scalars(select(DowntimeEvent.organization_id)).all(),
                session.scalars(select(QualityRecord.organization_id)).all(),
            )

        assert len(line_ids) >= 2
        assert len(tenant_ids_by_table[1]) >= 2
        assert len(tenant_ids_by_table[2]) >= 2
        assert len(tenant_ids_by_table[3]) >= 5
        assert tenant_ids_by_table[4]
        assert tenant_ids_by_table[5]
        assert all(
            row_organization_id == organization_id
            for table_organization_ids in tenant_ids_by_table
            for row_organization_id in table_organization_ids
        )
        visible_line_ids[slug] = set(line_ids)

    assert visible_line_ids["atlas-cablage"].isdisjoint(
        visible_line_ids["maghreb-plasturgie"]
    )


def test_seed_refuses_production_environment(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(settings, "app_env", "production")

    with pytest.raises(RuntimeError, match="disabled in production"):
        seed_development_data()
