"""Development-mode user authentication and tenant resolution."""

import logging
from uuid import UUID

from pydantic import BaseModel
from sqlalchemy import func, select

from src.auth.permissions import Role
from src.config.settings import settings
from src.database.connection import SessionLocal, tenant_session
from src.database.models import Membership, Organization, User

logger = logging.getLogger(__name__)


class AuthenticationError(ValueError):
    """Raised when a development user cannot be authenticated."""


class AuthenticatedUserContext(BaseModel):
    """Authenticated identity and selected active organization."""

    user_id: UUID
    email: str
    full_name: str
    organization_id: UUID
    organization_name: str
    role: Role


_LEGACY_ROLE_ALIASES = {"admin": Role.ORG_ADMIN}


def _reject_authentication(reason: str) -> AuthenticationError:
    logger.warning(
        "Development authentication rejected",
        extra={
            "event": "development_authentication_rejected",
            "reason": reason,
        },
    )
    return AuthenticationError(reason)


def authenticate_development_user(
    email: str, organization_slug: str | None = None
) -> AuthenticatedUserContext:
    """Authenticate an active development user and resolve an active membership."""
    if settings.app_env.casefold() == "production":
        raise _reject_authentication(
            "L'authentification de développement est désactivée en production."
        )
    if settings.auth_mode.casefold() != "development":
        raise _reject_authentication(
            "L'authentification de développement n'est pas activée."
        )

    normalized_email = email.strip().casefold()
    if not normalized_email:
        raise _reject_authentication("L'adresse e-mail est obligatoire.")

    with SessionLocal() as session:
        user = session.scalar(
            select(User).where(func.lower(User.email) == normalized_email)
        )
        if user is None:
            raise _reject_authentication("Utilisateur introuvable.")
        if user.status != "active":
            raise _reject_authentication("L'utilisateur n'est pas actif.")

        user_id = user.id
        user_email = user.email
        full_name = user.full_name

        organizations_query = select(Organization).where(
            Organization.status == "active"
        )
        if organization_slug is not None:
            organizations_query = organizations_query.where(
                Organization.slug == organization_slug.strip()
            )
        organizations = session.scalars(organizations_query).all()

    memberships: list[tuple[Organization, str]] = []
    for organization in organizations:
        with tenant_session(organization.id) as tenant_db:
            membership_role = tenant_db.scalar(
                select(Membership.role).where(
                    Membership.user_id == user_id,
                    Membership.organization_id == organization.id,
                    Membership.status == "active",
                )
            )
        if membership_role is not None:
            memberships.append((organization, membership_role))

    if not memberships:
        if organization_slug is not None and not organizations:
            reason = "Organisation active introuvable."
        else:
            reason = "Aucune adhésion active à une organisation active."
        raise _reject_authentication(reason)
    if len(memberships) > 1:
        raise _reject_authentication(
            "Plusieurs adhésions actives existent; précisez organization_slug."
        )

    organization, role_value = memberships[0]
    role = _LEGACY_ROLE_ALIASES.get(role_value)
    if role is None:
        try:
            role = Role(role_value)
        except ValueError as error:
            raise _reject_authentication(
                "Le rôle de l'adhésion n'est pas reconnu."
            ) from error

    logger.info(
        "Development user authenticated",
        extra={
            "event": "development_user_authenticated",
            "user_id": str(user_id),
            "organization_id": str(organization.id),
            "role": role.value,
        },
    )
    return AuthenticatedUserContext(
        user_id=user_id,
        email=user_email,
        full_name=full_name,
        organization_id=organization.id,
        organization_name=organization.name,
        role=role,
    )
