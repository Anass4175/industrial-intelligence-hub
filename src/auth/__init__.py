"""Authentication and role-based authorization."""

from src.auth.authentication import (
    AuthenticationError,
    AuthenticatedUserContext,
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
    "AuthenticationError",
    "AuthenticatedUserContext",
    "Permission",
    "PermissionDeniedError",
    "Role",
    "authenticate_development_user",
    "has_permission",
    "require_permission",
]
