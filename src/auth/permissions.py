"""Role and permission definitions for application authorization."""

from enum import Enum
from typing import TypeAlias


class Role(str, Enum):
    """Supported user roles."""

    PLATFORM_ADMIN = "platform_admin"
    ORG_ADMIN = "org_admin"
    PRODUCTION_MANAGER = "production_manager"
    QUALITY_MANAGER = "quality_manager"
    VIEWER = "viewer"


class Permission(str, Enum):
    """Actions protected by role-based authorization."""

    MANAGE_ORGANIZATIONS = "manage_organizations"
    MANAGE_USERS = "manage_users"
    IMPORT_DATA = "import_data"
    MANAGE_PRODUCTION_LINES = "manage_production_lines"
    VIEW_PRODUCTION_KPIS = "view_production_kpis"
    VIEW_QUALITY_KPIS = "view_quality_kpis"
    EXPORT_REPORTS = "export_reports"
    DELETE_IMPORT_BATCHES = "delete_import_batches"


ROLE_PERMISSIONS: dict[Role, frozenset[Permission]] = {
    Role.PLATFORM_ADMIN: frozenset(
        {
            Permission.MANAGE_ORGANIZATIONS,
            Permission.MANAGE_USERS,
        }
    ),
    Role.ORG_ADMIN: frozenset(
        {
            Permission.MANAGE_USERS,
            Permission.IMPORT_DATA,
            Permission.MANAGE_PRODUCTION_LINES,
            Permission.VIEW_PRODUCTION_KPIS,
            Permission.VIEW_QUALITY_KPIS,
            Permission.EXPORT_REPORTS,
            Permission.DELETE_IMPORT_BATCHES,
        }
    ),
    Role.PRODUCTION_MANAGER: frozenset(
        {
            Permission.IMPORT_DATA,
            Permission.VIEW_PRODUCTION_KPIS,
            Permission.VIEW_QUALITY_KPIS,
            Permission.EXPORT_REPORTS,
        }
    ),
    Role.QUALITY_MANAGER: frozenset(
        {
            Permission.IMPORT_DATA,
            Permission.VIEW_QUALITY_KPIS,
            Permission.EXPORT_REPORTS,
        }
    ),
    Role.VIEWER: frozenset(
        {
            Permission.VIEW_PRODUCTION_KPIS,
            Permission.VIEW_QUALITY_KPIS,
            Permission.EXPORT_REPORTS,
        }
    ),
}

RoleLike: TypeAlias = Role | str
PermissionLike: TypeAlias = Permission | str


class PermissionDeniedError(PermissionError):
    """Raised when a role attempts an action it is not allowed to perform."""

    def __init__(self, role: RoleLike, permission: PermissionLike) -> None:
        self.role = role
        self.permission = permission
        role_name = role.value if isinstance(role, Role) else str(role)
        permission_name = (
            permission.value
            if isinstance(permission, Permission)
            else str(permission)
        )
        super().__init__(
            f"Le rôle '{role_name}' n'est pas autorisé à effectuer "
            f"l'action '{permission_name}'."
        )


def has_permission(role: RoleLike, permission: PermissionLike) -> bool:
    """Return whether a role is granted a permission."""
    try:
        normalized_role = role if isinstance(role, Role) else Role(role)
        normalized_permission = (
            permission
            if isinstance(permission, Permission)
            else Permission(permission)
        )
    except ValueError:
        return False
    return normalized_permission in ROLE_PERMISSIONS[normalized_role]


def require_permission(role: RoleLike, permission: PermissionLike) -> None:
    """Raise PermissionDeniedError unless the role has the permission."""
    if not has_permission(role, permission):
        raise PermissionDeniedError(role, permission)
