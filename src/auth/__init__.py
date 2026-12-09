"""Authentication and role-based authorization."""

from src.auth.authentication import (
    AuthenticatedUserContext,
    AuthenticationError,
    authenticate_development_user,
)
from src.auth.permissions import (
    Permission,
    PermissionDeniedError,
    Role,
    has_permission,
    require_permission,
)

__all__ = [
    "AuthenticatedUserContext",
    "AuthenticationError",
    "Permission",
    "PermissionDeniedError",
    "Role",
    "authenticate_development_user",
    "has_permission",
    "require_permission",
]
