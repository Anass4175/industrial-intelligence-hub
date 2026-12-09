"""Integration tests for tenant-scoped Excel and PDF exports."""

from datetime import date
from io import BytesIO

import pytest
from openpyxl import load_workbook

from database.seed.dev_seed import seed_development_data
from src.auth.authentication import (
    AuthenticatedUserContext,
    authenticate_development_user,
)
from src.auth.permissions import PermissionDeniedError, Role
from src.reporting.excel_export import export_production_excel
from src.reporting.pdf_export import export_production_pdf

EXPECTED_SHEETS = [
    "Summary",
    "Production Records",
    "Downtime Analysis",
    "Quality Records",
    "KPI Definitions",
]


@pytest.fixture(scope="module", autouse=True)
def seeded_data() -> None:
    seed_development_data()


def _export_contexts() -> tuple[AuthenticatedUserContext, AuthenticatedUserContext]:
    return (
        authenticate_development_user("admin@atlas.local"),
        authenticate_development_user("prod@maghreb.local"),
    )


def test_exports_require_export_permission() -> None:
    atlas_context, _ = _export_contexts()
    platform_context = atlas_context.model_copy(
        update={"role": Role.PLATFORM_ADMIN}
    )

    with pytest.raises(PermissionDeniedError):
        export_production_excel(platform_context)
    with pytest.raises(PermissionDeniedError):
        export_production_pdf(platform_context)


def test_excel_export_has_expected_sheets_and_is_tenant_isolated() -> None:
    atlas_context, maghreb_context = _export_contexts()
    export_period = {
        "start_date": date(2025, 6, 2),
        "end_date": date(2025, 6, 6),
    }

    for context, expected_prefix, other_prefix in (
        (atlas_context, "AT-CAB-", "MP-INJ-"),
        (maghreb_context, "MP-INJ-", "AT-CAB-"),
    ):
        workbook_bytes = export_production_excel(context, **export_period)
        workbook = load_workbook(BytesIO(workbook_bytes), read_only=True)

        assert workbook.sheetnames == EXPECTED_SHEETS
        summary = workbook["Summary"]
        assert summary["B2"].value == context.organization_name

        records_sheet = workbook["Production Records"]
        line_codes = {
            row[1]
            for row in records_sheet.iter_rows(
                min_row=2, values_only=True
            )
            if row[1]
        }
        assert line_codes
        assert all(code.startswith(expected_prefix) for code in line_codes)
        assert all(not code.startswith(other_prefix) for code in line_codes)
        workbook.close()


def test_pdf_export_is_valid_and_empty_period_shows_na() -> None:
    atlas_context, _ = _export_contexts()
    pdf_bytes = export_production_pdf(
        atlas_context,
        start_date=date(1990, 1, 1),
        end_date=date(1990, 1, 31),
    )

    assert pdf_bytes.startswith(b"%PDF-")
    assert b"N/A" in pdf_bytes
