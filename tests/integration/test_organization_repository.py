"""Integration tests for tenant-scoped organization reference creation."""

from uuid import uuid4

import pytest
from sqlalchemy import delete

from database.seed.dev_seed import seed_development_data
from src.auth.authentication import authenticate_development_user
from src.database.connection import tenant_session
from src.database.models import ProductionLine, Product
from src.database.repositories import (
    DuplicateReferenceCodeError,
    create_product,
    create_production_line,
    get_organization,
)


def test_tenant_can_create_and_read_organization_references() -> None:
    seed_development_data()
    user_context = authenticate_development_user("admin@atlas.local")
    unique_code = f"UIH-{uuid4().hex[:10].upper()}"
    try:
        with tenant_session(user_context.organization_id) as session:
            organization = get_organization(session, user_context.organization_id)
            assert organization is not None
            assert organization.slug == "atlas-cablage"

            line = create_production_line(
                session,
                user_context.organization_id,
                unique_code,
                "Ligne de test",
            )
            product = create_product(
                session,
                user_context.organization_id,
                unique_code,
                "Produit de test",
                2.5,
            )
            assert line.status == "active"
            assert product.status == "active"
            assert float(product.ideal_cycle_time_seconds) == 2.5

        with pytest.raises(DuplicateReferenceCodeError):
            with tenant_session(user_context.organization_id) as session:
                create_production_line(
                    session,
                    user_context.organization_id,
                    unique_code,
                    "Code déjà utilisé",
                )

        with pytest.raises(ValueError, match="strictement positif"):
            with tenant_session(user_context.organization_id) as session:
                create_product(
                    session,
                    user_context.organization_id,
                    f"{unique_code}-ZERO",
                    "Cycle invalide",
                    0,
                )
    finally:
        with tenant_session(user_context.organization_id) as session:
            session.execute(
                delete(ProductionLine).where(
                    ProductionLine.organization_id == user_context.organization_id,
                    ProductionLine.code == unique_code,
                )
            )
            session.execute(
                delete(Product).where(
                    Product.organization_id == user_context.organization_id,
                    Product.code == unique_code,
                )
            )
