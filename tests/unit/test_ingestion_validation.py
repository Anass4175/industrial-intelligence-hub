"""Unit tests for file parsing, mapping, and production-row validation."""

from datetime import date
from hashlib import sha256
from io import BytesIO

import pandas as pd
import pytest
from openpyxl import Workbook

from src.config.settings import settings
from src.ingestion.column_mapping import (
    ColumnMappingError,
    REQUIRED_PRODUCTION_FIELDS,
    apply_column_mapping,
)
from src.ingestion.file_parser import (
    FileParseError,
    build_file_preview,
    parse_file,
)
from src.ingestion.validation import validate_production_data

AUTHORIZED_LINES = {"LINE-A"}
AUTHORIZED_PRODUCTS = {"PRODUCT-A"}


def _valid_row(**overrides: object) -> dict[str, object]:
    row: dict[str, object] = {
        "production_date": "2025-06-02",
        "production_line_code": "LINE-A",
        "product_code": "PRODUCT-A",
        "scheduled_time_minutes": 480,
        "planned_downtime_minutes": 30,
        "unplanned_downtime_minutes": 15,
        "total_quantity": 1000,
        "good_quantity": 980,
        "rejected_quantity": 20,
        "ideal_cycle_time_seconds": 5.5,
        "shift_code": "MATIN",
    }
    row.update(overrides)
    return row


def _error_codes(dataframe: pd.DataFrame) -> set[str]:
    report = validate_production_data(
        dataframe,
        authorized_production_line_codes=AUTHORIZED_LINES,
        authorized_product_codes=AUTHORIZED_PRODUCTS,
    )
    return {error.error_code for error in report.errors}


def test_parse_csv_and_build_preview() -> None:
    file_bytes = (
        "Date;Quantité\n2025-06-02;10\n2025-06-03;\n".encode("utf-8")
    )
    parsed = parse_file(file_bytes, "production.csv")
    preview = build_file_preview(parsed.dataframe, max_rows=1)

    assert parsed.file_hash == sha256(file_bytes).hexdigest()
    assert parsed.dataframe.columns.tolist() == ["Date", "Quantité"]
    assert preview["columns"] == ["Date", "Quantité"]
    assert preview["preview"] == [{"Date": "2025-06-02", "Quantité": 10}]
    assert preview["total_rows"] == 2
    assert preview["detected_types"]["Date"] in {"object", "str"}
    assert preview["missing_values"]["Quantité"] == 1


def test_parse_xlsx_and_build_preview() -> None:
    workbook = Workbook()
    worksheet = workbook.active
    worksheet.append(["Code", "Quantité"])
    worksheet.append(["LINE-A", 12])
    worksheet.append(["LINE-B", 18])
    buffer = BytesIO()
    workbook.save(buffer)
    file_bytes = buffer.getvalue()

    parsed = parse_file(file_bytes, "production.xlsx")
    preview = build_file_preview(parsed.dataframe)

    assert parsed.dataframe.to_dict(orient="records") == [
        {"Code": "LINE-A", "Quantité": 12},
        {"Code": "LINE-B", "Quantité": 18},
    ]
    assert preview["total_rows"] == 2
    assert len(preview["preview"]) == 2


def test_unsupported_file_extension_uses_e010() -> None:
    with pytest.raises(FileParseError) as error:
        parse_file(b"not a workbook", "production.txt")

    assert error.value.code == "E010"
    assert "E010" in str(error.value)


def test_file_size_limit_is_enforced(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(settings, "max_upload_size_mb", 0)

    with pytest.raises(FileParseError) as error:
        parse_file(b"x", "production.csv")

    assert error.value.code == "FILE_TOO_LARGE"


def test_custom_column_mapping_and_missing_required_columns() -> None:
    source = pd.DataFrame(
        {
            "Date atelier": ["2025-06-02"],
            "Ligne": ["LINE-A"],
            "Référence": ["PRODUCT-A"],
            "Temps planifié": [480],
            "Arrêt planifié": [30],
            "Arrêt non planifié": [15],
            "Quantité totale": [1000],
            "Quantité bonne": [980],
            "Rebuts": [20],
            "Cycle idéal": [5.5],
        }
    )
    mapping = {
        "Date atelier": "production_date",
        "Ligne": "production_line_code",
        "Référence": "product_code",
        "Temps planifié": "scheduled_time_minutes",
        "Arrêt planifié": "planned_downtime_minutes",
        "Arrêt non planifié": "unplanned_downtime_minutes",
        "Quantité totale": "total_quantity",
        "Quantité bonne": "good_quantity",
        "Rebuts": "rejected_quantity",
        "Cycle idéal": "ideal_cycle_time_seconds",
    }

    mapped = apply_column_mapping(source, mapping)

    assert list(mapped.columns) == list(REQUIRED_PRODUCTION_FIELDS) + ["shift_code"]
    assert mapped.loc[0, "production_line_code"] == "LINE-A"
    assert pd.isna(mapped.loc[0, "shift_code"])

    with pytest.raises(ColumnMappingError) as error:
        apply_column_mapping(source, {"Date atelier": "production_date"})

    assert error.value.error_code == "E001"
    assert "production_line_code" in error.value.missing_columns
    assert all(item["error_code"] == "E001" for item in error.value.errors)


def test_valid_row_is_normalized_to_standard_types() -> None:
    dataframe = pd.DataFrame(
        [
            _valid_row(
                production_date="31/12/2025",
                production_line_code=" LINE-A ",
                product_code=" PRODUCT-A ",
                scheduled_time_minutes="480,5",
                planned_downtime_minutes="30,0",
                unplanned_downtime_minutes="15,5",
                total_quantity="1 000",
                good_quantity="980",
                rejected_quantity="20",
                ideal_cycle_time_seconds="5,5",
                shift_code=" MATIN ",
            )
        ]
    )

    report = validate_production_data(
        dataframe,
        authorized_production_line_codes=AUTHORIZED_LINES,
        authorized_product_codes=AUTHORIZED_PRODUCTS,
    )

    assert report.total_rows == 1
    assert report.errors == []
    assert report.rejected_rows == []
    assert report.valid_rows == [
        {
            "production_date": date(2025, 12, 31),
            "production_line_code": "LINE-A",
            "product_code": "PRODUCT-A",
            "shift_code": "MATIN",
            "scheduled_time_minutes": 480.5,
            "planned_downtime_minutes": 30.0,
            "unplanned_downtime_minutes": 15.5,
            "ideal_cycle_time_seconds": 5.5,
            "total_quantity": 1000,
            "good_quantity": 980,
            "rejected_quantity": 20,
        }
    ]


@pytest.mark.parametrize(
    ("overrides", "expected_code"),
    [
        ({"production_date": "31-NotADate-2025"}, "E002"),
        ({"scheduled_time_minutes": "quatre cent"}, "E003"),
        ({"total_quantity": -1}, "E004"),
        ({"production_line_code": "UNKNOWN-LINE"}, "E005"),
        ({"product_code": "UNKNOWN-PRODUCT"}, "E006"),
        ({"good_quantity": 970}, "E007"),
        ({"planned_downtime_minutes": 481}, "E008"),
        ({"unplanned_downtime_minutes": 451}, "E008"),
        ({"ideal_cycle_time_seconds": 0}, "E008"),
    ],
)
def test_validation_reports_production_row_errors(
    overrides: dict[str, object], expected_code: str
) -> None:
    report = validate_production_data(
        pd.DataFrame([_valid_row(**overrides)]),
        authorized_production_line_codes=AUTHORIZED_LINES,
        authorized_product_codes=AUTHORIZED_PRODUCTS,
    )

    assert len(report.valid_rows) == 0
    assert len(report.rejected_rows) == 1
    assert expected_code in {error.error_code for error in report.errors}
    assert all(error.error_message for error in report.errors)


def test_duplicate_business_key_is_rejected_with_e009() -> None:
    report = validate_production_data(
        pd.DataFrame([_valid_row(), _valid_row()]),
        authorized_production_line_codes=AUTHORIZED_LINES,
        authorized_product_codes=AUTHORIZED_PRODUCTS,
    )

    assert len(report.valid_rows) == 1
    assert len(report.rejected_rows) == 1
    assert [error.error_code for error in report.errors] == ["E009"]
    assert report.errors[0].row_number == 3
