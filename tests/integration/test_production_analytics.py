"""Integration tests for tenant-scoped production analytics."""

from datetime import date
from uuid import UUID

from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session

from database.seed.dev_seed import seed_development_data
from src.analytics.production_analytics import analyze_production_period
from src.config.settings import settings
from src.database.connection import tenant_session
from src.database.models import Organization, ProductionLine
from src.database.repositories.production_repository import (
    get_downtime_events,
    get_production_records,
    get_quality_records,
)


def _seed_organization_ids() -> dict[str, UUID]:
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


def test_production_analytics_filters_are_tenant_isolated() -> None:
    seed_development_data()
    organization_ids = _seed_organization_ids()

    assert set(organization_ids) == {"atlas-cablage", "maghreb-plasturgie"}
    visible_line_ids: dict[str, set[UUID]] = {}
    analyses = {}
    for slug, organization_id in organization_ids.items():
        with tenant_session(organization_id) as session:
            line_ids = session.scalars(
                select(ProductionLine.id).order_by(ProductionLine.code)
            ).all()
            first_line_id = line_ids[0]
            all_records = get_production_records(session)
            assert len(all_records) == 5
            assert [record.production_date for record in all_records] == sorted(
                record.production_date for record in all_records
            )
            assert all(
                record.organization_id == organization_id
                for record in all_records
            )

            filtered_records = get_production_records(
                session,
                start_date=date(2025, 6, 3),
                end_date=date(2025, 6, 4),
                production_line_id=first_line_id,
            )
            assert len(filtered_records) == 1
            assert filtered_records[0].production_date == date(2025, 6, 4)
            assert all(
                record.product_id == filtered_records[0].product_id
                for record in get_production_records(
                    session, product_id=filtered_records[0].product_id
                )
            )
            assert all(
                record.shift_id == filtered_records[0].shift_id
                for record in get_production_records(
                    session, shift_id=filtered_records[0].shift_id
                )
            )

            date_filtered_events = get_downtime_events(
                session,
                start_date=date(2025, 6, 2),
                end_date=date(2025, 6, 4),
                production_line_id=first_line_id,
            )
            assert len(date_filtered_events) == 2
            assert all(event.is_planned for event in date_filtered_events)
            assert (
                get_downtime_events(
                    session,
                    start_date=date(2025, 6, 2),
                    end_date=date(2025, 6, 4),
                    production_line_id=first_line_id,
                    include_planned=False,
                )
                == []
            )

            quality_records = get_quality_records(
                session,
                start_date=date(2025, 6, 2),
                end_date=date(2025, 6, 4),
                production_line_id=first_line_id,
            )
            assert len(quality_records) == 2
            assert all(
                quality.organization_id == organization_id
                for quality in quality_records
            )

            analysis = analyze_production_period(
                session,
                start_date=date(2025, 6, 2),
                end_date=date(2025, 6, 6),
                production_line_id=first_line_id,
            )
            line_records = get_production_records(
                session, production_line_id=first_line_id
            )
            assert analysis["kpis"].total_quantity == sum(
                record.total_quantity for record in line_records
            )
            assert [item.category for item in analysis["downtime_pareto"]] == [
                "preventive maintenance",
                "planned cleaning",
            ]
            assert analysis["downtime_pareto"][-1].cumulative_pct == 100.0

        visible_line_ids[slug] = set(line_ids)
        analyses[slug] = analysis

    assert visible_line_ids["atlas-cablage"].isdisjoint(
        visible_line_ids["maghreb-plasturgie"]
    )
    assert (
        analyses["atlas-cablage"]["kpis"].ideal_production_time_minutes
        != analyses["maghreb-plasturgie"]["kpis"].ideal_production_time_minutes
    )
