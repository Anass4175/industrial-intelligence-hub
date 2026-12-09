"""Unit tests for the SRS role-to-permission matrix."""

import pytest

from src.auth.permissions import (
    ROLE_PERMISSIONS,
    Permission,
    PermissionDeniedError,
    Role,
    has_permission,
    require_permission,
)


@pytest.mark.parametrize(
    ("role", "expected_permissions"),
    [
        (
            Role.PLATFORM_ADMIN,
            {
                Permission.MANAGE_ORGANIZATIONS,
                Permission.MANAGE_USERS,
            },
        ),
        (
            Role.ORG_ADMIN,
            {
                Permission.MANAGE_USERS,
                Permission.IMPORT_DATA,
                Permission.MANAGE_PRODUCTION_LINES,
                Permission.VIEW_PRODUCTION_KPIS,
                Permission.VIEW_QUALITY_KPIS,
                Permission.EXPORT_REPORTS,
                Permission.DELETE_IMPORT_BATCHES,
            },
        ),
        (
            Role.PRODUCTION_MANAGER,
            {
                Permission.IMPORT_DATA,
                Permission.VIEW_PRODUCTION_KPIS,
                Permission.VIEW_QUALITY_KPIS,
                Permission.EXPORT_REPORTS,
            },
        ),
        (
            Role.QUALITY_MANAGER,
            {
                Permission.IMPORT_DATA,
                Permission.VIEW_QUALITY_KPIS,
                Permission.EXPORT_REPORTS,
            },
        ),
        (
            Role.VIEWER,
            {
                Permission.VIEW_PRODUCTION_KPIS,
                Permission.VIEW_QUALITY_KPIS,
                Permission.EXPORT_REPORTS,
            },
        ),
    ],
)
def test_role_permissions_match_srs_matrix(
    role: Role, expected_permissions: set[Permission]
) -> None:
    assert ROLE_PERMISSIONS[role] == frozenset(expected_permissions)
    for permission in Permission:
        assert has_permission(role, permission) == (
            permission in expected_permissions
        )


@pytest.mark.parametrize(
    "permission",
    [
        Permission.IMPORT_DATA,
        Permission.MANAGE_PRODUCTION_LINES,
        Permission.DELETE_IMPORT_BATCHES,
        Permission.MANAGE_USERS,
    ],
)
def test_viewer_cannot_escalate_privileges(permission: Permission) -> None:
    assert not has_permission(Role.VIEWER, permission)

    with pytest.raises(PermissionDeniedError):
        require_permission(Role.VIEWER, permission)


@pytest.mark.parametrize(
    "permission",
    [
        Permission.IMPORT_DATA,
        Permission.MANAGE_PRODUCTION_LINES,
        Permission.DELETE_IMPORT_BATCHES,
        Permission.VIEW_PRODUCTION_KPIS,
        Permission.VIEW_QUALITY_KPIS,
    ],
)
def test_platform_admin_has_no_default_operational_access(
    permission: Permission,
) -> None:
    assert not has_permission(Role.PLATFORM_ADMIN, permission)


def test_granted_permission_passes_require_permission() -> None:
    require_permission(Role.ORG_ADMIN, Permission.DELETE_IMPORT_BATCHES)


def test_unknown_role_or_permission_is_denied() -> None:
    assert not has_permission("unknown_role", Permission.VIEW_PRODUCTION_KPIS)
    assert not has_permission(Role.VIEWER, "unknown_permission")
