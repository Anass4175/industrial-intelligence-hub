"""Normalize and validate rows for production data imports."""

from datetime import date
from typing import Any

import pandas as pd
from pydantic import BaseModel, Field

from src.cleaning.normalization import (
    normalize_code,
    normalize_date,
    normalize_integer,
    normalize_number,
)
from src.ingestion.column_mapping import (
    OPTIONAL_PRODUCTION_FIELDS,
    REQUIRED_PRODUCTION_FIELDS,
)


class ValidationErrorDetail(BaseModel):
    """An import validation issue linked to a source row and column."""

    row_number: int | None
    column_name: str | None
    error_code: str
    error_message: str


class ValidationReport(BaseModel):
    """Normalized valid rows, rejected source rows, and validation details."""

    total_rows: int
    valid_rows: list[dict[str, Any]]
    rejected_rows: list[dict[str, Any]]
    errors: list[ValidationErrorDetail]
    valid_row_numbers: list[int] = Field(default_factory=list)


_FLOAT_FIELDS = (
    "scheduled_time_minutes",
    "planned_downtime_minutes",
    "unplanned_downtime_minutes",
    "ideal_cycle_time_seconds",
)
_INTEGER_FIELDS = ("total_quantity", "good_quantity", "rejected_quantity")
_CODE_FIELDS = ("production_line_code", "product_code")


def _error(
    row_number: int | None,
    column_name: str | None,
    error_code: str,
    message: str,
) -> ValidationErrorDetail:
    return ValidationErrorDetail(
        row_number=row_number,
        column_name=column_name,
        error_code=error_code,
        error_message=message,
    )


def validate_production_data(
    dataframe: pd.DataFrame,
    authorized_production_line_codes: set[str],
    authorized_product_codes: set[str],
) -> ValidationReport:
    """Normalize production rows and collect SRS validation errors."""
    errors: list[ValidationErrorDetail] = []
    missing_columns = [
        column
        for column in REQUIRED_PRODUCTION_FIELDS
        if column not in dataframe.columns
    ]
    for column in missing_columns:
        errors.append(
            _error(
                None,
                column,
                "E001",
                f"La colonne obligatoire '{column}' est absente du fichier.",
            )
        )

    source_rows = dataframe.to_dict(orient="records")
    if missing_columns:
        return ValidationReport(
            total_rows=len(dataframe),
            valid_rows=[],
            rejected_rows=source_rows,
            errors=errors,
        )

    allowed_lines = {normalize_code(code) for code in authorized_production_line_codes}
    allowed_products = {normalize_code(code) for code in authorized_product_codes}
    valid_rows: list[dict[str, Any]] = []
    valid_row_numbers: list[int] = []
    rejected_rows: list[dict[str, Any]] = []
    seen_business_keys: set[tuple[date, str, str, str | None]] = set()

    for row_number, source_row in enumerate(source_rows, start=2):
        row_errors: list[ValidationErrorDetail] = []
        normalized: dict[str, Any] = {}

        try:
            normalized["production_date"] = normalize_date(
                source_row["production_date"]
            )
        except (TypeError, ValueError):
            row_errors.append(
                _error(
                    row_number,
                    "production_date",
                    "E002",
                    "La date de production est invalide; utilisez AAAA-MM-JJ "
                    "ou JJ/MM/AAAA.",
                )
            )

        for column_name, allowed_codes, error_code, label in (
            (
                "production_line_code",
                allowed_lines,
                "E005",
                "La ligne de production",
            ),
            ("product_code", allowed_products, "E006", "Le produit"),
        ):
            code = normalize_code(source_row[column_name])
            normalized[column_name] = code
            if code not in allowed_codes:
                row_errors.append(
                    _error(
                        row_number,
                        column_name,
                        error_code,
                        f"{label} '{code}' n'est pas reconnu.",
                    )
                )

        shift_value = source_row.get(OPTIONAL_PRODUCTION_FIELDS[0])
        normalized["shift_code"] = normalize_code(shift_value) or None

        for column_name in _FLOAT_FIELDS:
            try:
                value = normalize_number(source_row[column_name])
            except (TypeError, ValueError):
                row_errors.append(
                    _error(
                        row_number,
                        column_name,
                        "E003",
                        f"La valeur numérique de '{column_name}' est invalide.",
                    )
                )
                continue
            normalized[column_name] = value
            if column_name == "ideal_cycle_time_seconds":
                if value <= 0:
                    row_errors.append(
                        _error(
                            row_number,
                            column_name,
                            "E008",
                            "Le temps de cycle idéal doit être strictement positif.",
                        )
                    )
            elif value < 0:
                row_errors.append(
                    _error(
                        row_number,
                        column_name,
                        "E004",
                        f"La durée '{column_name}' ne peut pas être négative.",
                    )
                )

        for column_name in _INTEGER_FIELDS:
            try:
                value = normalize_integer(source_row[column_name])
            except (TypeError, ValueError):
                row_errors.append(
                    _error(
                        row_number,
                        column_name,
                        "E003",
                        f"La valeur numérique de '{column_name}' est invalide.",
                    )
                )
                continue
            normalized[column_name] = value
            if value < 0:
                row_errors.append(
                    _error(
                        row_number,
                        column_name,
                        "E004",
                        f"La quantité '{column_name}' ne peut pas être négative.",
                    )
                )

        if all(
            field in normalized
            for field in (
                "scheduled_time_minutes",
                "planned_downtime_minutes",
                "unplanned_downtime_minutes",
            )
        ):
            scheduled = normalized["scheduled_time_minutes"]
            planned = normalized["planned_downtime_minutes"]
            unplanned = normalized["unplanned_downtime_minutes"]
            if planned > scheduled:
                row_errors.append(
                    _error(
                        row_number,
                        "planned_downtime_minutes",
                        "E008",
                        "L'arrêt planifié dépasse le temps total planifié.",
                    )
                )
            elif unplanned > scheduled - planned:
                row_errors.append(
                    _error(
                        row_number,
                        "unplanned_downtime_minutes",
                        "E008",
                        "L'arrêt non planifié dépasse le temps restant après "
                        "l'arrêt planifié.",
                    )
                )

        if all(field in normalized for field in _INTEGER_FIELDS):
            if (
                normalized["good_quantity"] + normalized["rejected_quantity"]
                != normalized["total_quantity"]
            ):
                row_errors.append(
                    _error(
                        row_number,
                        None,
                        "E007",
                        "Les quantités bonnes et rejetées doivent totaliser la "
                        "quantité produite.",
                    )
                )

        if all(
            field in normalized
            for field in ("production_date", "production_line_code", "product_code")
        ):
            business_key = (
                normalized["production_date"],
                normalized["production_line_code"],
                normalized["product_code"],
                normalized["shift_code"],
            )
            if business_key in seen_business_keys:
                row_errors.append(
                    _error(
                        row_number,
                        None,
                        "E009",
                        "Cette ligne du fichier duplique la même date, ligne, "
                        "produit et équipe.",
                    )
                )
            elif not row_errors:
                seen_business_keys.add(business_key)

        if row_errors:
            rejected_rows.append(source_row)
            errors.extend(row_errors)
        else:
            valid_rows.append(normalized)
            valid_row_numbers.append(row_number)

    return ValidationReport(
        total_rows=len(dataframe),
        valid_rows=valid_rows,
        rejected_rows=rejected_rows,
        errors=errors,
        valid_row_numbers=valid_row_numbers,
    )
