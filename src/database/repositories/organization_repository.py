"""Organization settings and tenant-owned reference creation."""

from decimal import Decimal, InvalidOperation
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from src.cleaning.normalization import normalize_code
from src.database.models import (
    Organization,
    ProductionLine,
    Product,
)


class DuplicateReferenceCodeError(ValueError):
    """Raised when a production line or product code already exists."""


def get_organization(
    session: Session, organization_id: UUID
) -> Organization | None:
    """Return one organization by ID within the current database session."""
    return session.scalar(
        select(Organization).where(Organization.id == organization_id)
    )


def _flush_reference(session: Session, constraint_name: str) -> None:
    try:
        session.flush()
    except IntegrityError as error:
        actual_constraint = getattr(
            getattr(error.orig, "diag", None), "constraint_name", None
        )
        if actual_constraint == constraint_name:
            raise DuplicateReferenceCodeError(
                "Ce code existe déjà dans cette organisation."
            ) from error
        raise


def create_production_line(
    session: Session,
    organization_id: UUID,
    code: str,
    name: str,
    description: str | None = None,
) -> ProductionLine:
    """Create an active production line belonging to the current tenant."""
    normalized_code = normalize_code(code)
    normalized_name = name.strip()
    if not normalized_code or not normalized_name:
        raise ValueError("Le code et le nom de la ligne sont obligatoires.")
    if session.scalar(
        select(ProductionLine.id).where(
            ProductionLine.organization_id == organization_id,
            ProductionLine.code == normalized_code,
        )
    ):
        raise DuplicateReferenceCodeError(
            "Une ligne de production utilise déjà ce code."
        )

    line = ProductionLine(
        organization_id=organization_id,
        code=normalized_code,
        name=normalized_name,
        description=description.strip() or None if description else None,
        status="active",
    )
    session.add(line)
    _flush_reference(session, "uq_production_lines_organization_code")
    return line


def create_product(
    session: Session,
    organization_id: UUID,
    code: str,
    name: str,
    ideal_cycle_time_seconds: Decimal | float | int,
    unit_of_measure: str = "piece",
) -> Product:
    """Create an active product with a positive ideal cycle time."""
    normalized_code = normalize_code(code)
    normalized_name = name.strip()
    normalized_unit = unit_of_measure.strip()
    if not normalized_code or not normalized_name or not normalized_unit:
        raise ValueError("Le code, le nom et l'unité du produit sont obligatoires.")
    try:
        cycle_time = Decimal(str(ideal_cycle_time_seconds))
    except InvalidOperation as error:
        raise ValueError("Le temps de cycle idéal doit être un nombre positif.") from error
    if not cycle_time.is_finite() or cycle_time <= 0:
        raise ValueError("Le temps de cycle idéal doit être strictement positif.")
    if session.scalar(
        select(Product.id).where(
            Product.organization_id == organization_id,
            Product.code == normalized_code,
        )
    ):
        raise DuplicateReferenceCodeError(
            "Un produit utilise déjà ce code dans cette organisation."
        )

    product = Product(
        organization_id=organization_id,
        code=normalized_code,
        name=normalized_name,
        ideal_cycle_time_seconds=cycle_time,
        unit_of_measure=normalized_unit,
        status="active",
    )
    session.add(product)
    _flush_reference(session, "uq_products_organization_code")
    return product
