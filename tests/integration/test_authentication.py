"""Integration tests for development authentication and membership resolution."""

from uuid import uuid4

import pytest
from sqlalchemy import create_engine, delete, select
from sqlalchemy.orm import Session

from database.seed.dev_seed import seed_development_data
from src.auth.authentication import (
    AuthenticationError,
    authenticate_development_user,
)
from src.auth.permissions import Role
from src.config.settings import settings
from src.database.models import Membership, Organization, User


@pytest.fixture(scope="module", autouse=True)
def seeded_users() -> None:
    seed_development_data()


def test_authenticates_seeded_development_users() -> None:
    atlas_user = authenticate_development_user("admin@atlas.local")
    maghreb_user = authenticate_development_user(
        "prod@maghreb.local", organization_slug="maghreb-plasturgie"
    )

    assert atlas_user.email == "admin@atlas.local"
    assert atlas_user.organization_name == "Atlas Cablage"
    assert atlas_user.role is Role.ORG_ADMIN
    assert maghreb_user.email == "prod@maghreb.local"
    assert maghreb_user.organization_name == "Maghreb Plasturgie"
    assert maghreb_user.role is Role.PRODUCTION_MANAGER


def test_unknown_user_is_rejected() -> None:
    with pytest.raises(AuthenticationError, match="introuvable"):
        authenticate_development_user("missing-user@atlas.local")


def test_inactive_user_is_rejected() -> None:
    engine = create_engine(settings.migration_database_url, pool_pre_ping=True)
    user_id = uuid4()
    try:
        with Session(engine) as session, session.begin():
            organization = session.scalar(
                select(Organization).where(Organization.slug == "atlas-cablage")
            )
            assert organization is not None
            user = User(
                id=user_id,
                email=f"inactive-{uuid4().hex}@atlas.local",
                full_name="Inactive Test User",
                status="inactive",
            )
            session.add(user)
            session.flush()
            session.add(
                Membership(
                    organization_id=organization.id,
                    user_id=user.id,
                    role=Role.ORG_ADMIN.value,
                    status="active",
                )
            )
            inactive_email = user.email

        with pytest.raises(AuthenticationError, match="pas actif"):
            authenticate_development_user(inactive_email)
    finally:
        with Session(engine) as session, session.begin():
            session.execute(delete(Membership).where(Membership.user_id == user_id))
            session.execute(delete(User).where(User.id == user_id))
        engine.dispose()


def test_development_authentication_is_refused_in_production(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(settings, "app_env", "production")

    with pytest.raises(AuthenticationError, match="désactivée en production"):
        authenticate_development_user("admin@atlas.local")


def test_development_authentication_requires_development_auth_mode(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(settings, "auth_mode", "oidc")

    with pytest.raises(AuthenticationError, match="n'est pas activée"):
        authenticate_development_user("admin@atlas.local")
