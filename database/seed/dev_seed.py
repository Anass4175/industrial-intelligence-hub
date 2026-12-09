"""Create deterministic synthetic data for local development."""

from datetime import date, datetime, time, timedelta, timezone
from decimal import Decimal
from typing import Any, TypeVar

from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session, sessionmaker

from src.config.settings import settings
from src.database.connection import Base
from src.database.models import (
    DowntimeEvent,
    Membership,
    Organization,
    ProductionLine,
    ProductionRecord,
    Product,
    QualityRecord,
    Shift,
    User,
)

ModelType = TypeVar("ModelType", bound=Base)
SeedSummary = dict[str, dict[str, int]]


def _get_or_create(
    session: Session,
    model: type[ModelType],
    lookup: dict[str, Any],
    values: dict[str, Any],
    summary: SeedSummary,
    entity: str,
) -> ModelType:
    instance = session.scalar(select(model).filter_by(**lookup))
    if instance is not None:
        summary[entity]["already_present"] += 1
        return instance

    instance = model(**values)
    session.add(instance)
    session.flush()
    summary[entity]["created"] += 1
    return instance


def _new_summary() -> SeedSummary:
    entities = (
        "organizations",
        "users",
        "memberships",
        "production_lines",
        "products",
        "shifts",
        "production_records",
        "downtime_events",
        "quality_records",
    )
    return {
        entity: {"created": 0, "already_present": 0}
        for entity in entities
    }


def seed_development_data() -> SeedSummary:
    """Idempotently seed demo tenants and realistic production data."""
    if settings.app_env.casefold() == "production":
        raise RuntimeError("Development seeding is disabled in production.")

    engine = create_engine(settings.migration_database_url, pool_pre_ping=True)
    session_factory = sessionmaker(bind=engine)
    summary = _new_summary()

    try:
        with session_factory.begin() as session:
            organization_specs = (
                {
                    "slug": "atlas-cablage",
                    "name": "Atlas Cablage",
                    "industry_type": "cable manufacturing",
                    "country": "Morocco",
                },
                {
                    "slug": "maghreb-plasturgie",
                    "name": "Maghreb Plasturgie",
                    "industry_type": "plastics manufacturing",
                    "country": "Tunisia",
                },
            )
            organizations: dict[str, Organization] = {}
            for values in organization_specs:
                organization = _get_or_create(
                    session,
                    Organization,
                    {"slug": values["slug"]},
                    values,
                    summary,
                    "organizations",
                )
                organizations[organization.slug] = organization

            user_specs = (
                {
                    "email": "admin@atlas.local",
                    "full_name": "Atlas Development Admin",
                    "auth_provider_id": None,
                    "organization_slug": "atlas-cablage",
                    "role": "admin",
                },
                {
                    "email": "prod@maghreb.local",
                    "full_name": "Maghreb Production Manager",
                    "auth_provider_id": None,
                    "organization_slug": "maghreb-plasturgie",
                    "role": "production_manager",
                },
            )
            for specification in user_specs:
                user_values = {
                    "email": specification["email"],
                    "full_name": specification["full_name"],
                    "auth_provider_id": specification["auth_provider_id"],
                }
                user = _get_or_create(
                    session,
                    User,
                    {"email": specification["email"]},
                    user_values,
                    summary,
                    "users",
                )
                _get_or_create(
                    session,
                    Membership,
                    {
                        "organization_id": organizations[
                            specification["organization_slug"]
                        ].id,
                        "user_id": user.id,
                    },
                    {
                        "organization_id": organizations[
                            specification["organization_slug"]
                        ].id,
                        "user_id": user.id,
                        "role": specification["role"],
                        "status": "active",
                    },
                    summary,
                    "memberships",
                )

            lines: dict[str, list[ProductionLine]] = {}
            products: dict[str, list[Product]] = {}
            shifts: dict[str, list[Shift]] = {}

            production_specs = (
                {
                    "slug": "atlas-cablage",
                    "line_prefix": "AT-CAB",
                    "line_names": ("Cable Extrusion 1", "Cable Assembly 2"),
                    "product_prefix": "AT-WIRE",
                    "product_names": ("Copper Cable 2.5mm", "Industrial Cable 4mm"),
                    "cycle_times": (Decimal("5.2000"), Decimal("7.8000")),
                },
                {
                    "slug": "maghreb-plasturgie",
                    "line_prefix": "MP-INJ",
                    "line_names": ("Injection Molding 1", "Injection Molding 2"),
                    "product_prefix": "MP-POLY",
                    "product_names": ("Polymer Housing Small", "Polymer Housing Large"),
                    "cycle_times": (Decimal("8.5000"), Decimal("12.0000")),
                },
            )
            for specification in production_specs:
                organization = organizations[specification["slug"]]
                organization_lines = []
                organization_products = []
                organization_shifts = []

                for index, name in enumerate(specification["line_names"], start=1):
                    code = f"{specification['line_prefix']}-{index:02d}"
                    organization_lines.append(
                        _get_or_create(
                            session,
                            ProductionLine,
                            {"organization_id": organization.id, "code": code},
                            {
                                "organization_id": organization.id,
                                "code": code,
                                "name": name,
                                "status": "active",
                            },
                            summary,
                            "production_lines",
                        )
                    )

                for index, name in enumerate(specification["product_names"], start=1):
                    code = f"{specification['product_prefix']}-{index:02d}"
                    organization_products.append(
                        _get_or_create(
                            session,
                            Product,
                            {"organization_id": organization.id, "code": code},
                            {
                                "organization_id": organization.id,
                                "code": code,
                                "name": name,
                                "unit_of_measure": "piece",
                                "ideal_cycle_time_seconds": specification["cycle_times"][
                                    index - 1
                                ],
                                "status": "active",
                            },
                            summary,
                            "products",
                        )
                    )

                for code, name, start, end in (
                    ("MATIN", "Morning Shift", time(6), time(14)),
                    ("APRES_MIDI", "Afternoon Shift", time(14), time(22)),
                ):
                    organization_shifts.append(
                        _get_or_create(
                            session,
                            Shift,
                            {"organization_id": organization.id, "code": code},
                            {
                                "organization_id": organization.id,
                                "code": code,
                                "name": name,
                                "start_time": start,
                                "end_time": end,
                            },
                            summary,
                            "shifts",
                        )
                    )

                lines[specification["slug"]] = organization_lines
                products[specification["slug"]] = organization_products
                shifts[specification["slug"]] = organization_shifts

            records: dict[str, list[ProductionRecord]] = {}
            first_production_date = date(2025, 6, 2)
            for specification in production_specs:
                slug = specification["slug"]
                organization = organizations[slug]
                organization_records = []

                for index in range(5):
                    production_date = first_production_date + timedelta(days=index)
                    line = lines[slug][index % 2]
                    product = products[slug][(index + index // 2) % 2]
                    shift = shifts[slug][index % 2]
                    total_quantity = 4800 + index * 75
                    rejected_quantity = 32 + index * 4
                    values = {
                        "organization_id": organization.id,
                        "import_batch_id": None,
                        "production_line_id": line.id,
                        "product_id": product.id,
                        "shift_id": shift.id,
                        "production_date": production_date,
                        "scheduled_time_minutes": Decimal("480.00"),
                        "planned_downtime_minutes": Decimal(
                            "30.00" if index % 2 == 0 else "45.00"
                        ),
                        "unplanned_downtime_minutes": Decimal(
                            "12.00" if index % 2 == 0 else "18.00"
                        ),
                        "total_quantity": total_quantity,
                        "good_quantity": total_quantity - rejected_quantity,
                        "rejected_quantity": rejected_quantity,
                        "ideal_cycle_time_seconds": product.ideal_cycle_time_seconds,
                    }
                    organization_records.append(
                        _get_or_create(
                            session,
                            ProductionRecord,
                            {
                                "organization_id": organization.id,
                                "production_date": production_date,
                                "production_line_id": line.id,
                                "product_id": product.id,
                                "shift_id": shift.id,
                            },
                            values,
                            summary,
                            "production_records",
                        )
                    )

                records[slug] = organization_records

            downtime_specs = (
                (0, "preventive maintenance", True, time(10, 0), Decimal("30.00")),
                (1, "equipment failure", False, time(9, 15), Decimal("18.00")),
                (2, "planned cleaning", True, time(13, 0), Decimal("15.00")),
            )
            quality_specs = (
                (0, "surface scratch", 12),
                (2, "dimension variance", 5),
            )
            for slug, organization in organizations.items():
                for record_index, category, is_planned, event_start, duration in downtime_specs:
                    record = records[slug][record_index]
                    start_time = datetime.combine(
                        record.production_date, event_start, tzinfo=timezone.utc
                    )
                    _get_or_create(
                        session,
                        DowntimeEvent,
                        {
                            "organization_id": organization.id,
                            "production_record_id": record.id,
                            "downtime_category": category,
                            "start_time": start_time,
                        },
                        {
                            "organization_id": organization.id,
                            "production_record_id": record.id,
                            "downtime_category": category,
                            "is_planned": is_planned,
                            "start_time": start_time,
                            "end_time": start_time + timedelta(minutes=int(duration)),
                            "duration_minutes": duration,
                            "description": f"Synthetic development event: {category}.",
                        },
                        summary,
                        "downtime_events",
                    )

                for record_index, defect_type, defect_quantity in quality_specs:
                    record = records[slug][record_index]
                    _get_or_create(
                        session,
                        QualityRecord,
                        {
                            "organization_id": organization.id,
                            "production_record_id": record.id,
                            "defect_type": defect_type,
                            "inspection_date": record.production_date,
                        },
                        {
                            "organization_id": organization.id,
                            "production_record_id": record.id,
                            "defect_type": defect_type,
                            "defect_quantity": defect_quantity,
                            "inspection_date": record.production_date,
                            "description": "Synthetic development quality record.",
                        },
                        summary,
                        "quality_records",
                    )
    finally:
        engine.dispose()

    print("Development seed summary:")
    for entity, counts in summary.items():
        print(
            f"  {entity}: {counts['created']} created, "
            f"{counts['already_present']} already present"
        )
    return summary


if __name__ == "__main__":
    seed_development_data()
