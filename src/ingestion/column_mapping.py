"""Map user-provided headers to standard production import fields."""

from typing import Any

import pandas as pd

REQUIRED_PRODUCTION_FIELDS = (
    "production_date",
    "production_line_code",
    "product_code",
    "scheduled_time_minutes",
    "planned_downtime_minutes",
    "unplanned_downtime_minutes",
    "total_quantity",
    "good_quantity",
    "rejected_quantity",
    "ideal_cycle_time_seconds",
)
OPTIONAL_PRODUCTION_FIELDS = ("shift_code",)
STANDARD_PRODUCTION_FIELDS = (
    *REQUIRED_PRODUCTION_FIELDS,
    *OPTIONAL_PRODUCTION_FIELDS,
)


class ColumnMappingError(ValueError):
    """A mapping error containing structured E001 details."""

    def __init__(self, missing_columns: list[str]) -> None:
        self.error_code = "E001"
        self.missing_columns = missing_columns
        self.errors = [
            {
                "row_number": None,
                "column_name": column,
                "error_code": "E001",
                "error_message": (
                    f"La colonne obligatoire '{column}' est absente ou non associée."
                ),
            }
            for column in missing_columns
        ]
        message = "; ".join(error["error_message"] for error in self.errors)
        super().__init__(message)


def apply_column_mapping(
    dataframe: pd.DataFrame, mapping: dict[str, str]
) -> pd.DataFrame:
    """Return standard-named columns using target-to-source or source-to-target mapping."""
    source_by_field = {
        field: field
        for field in STANDARD_PRODUCTION_FIELDS
        if field in dataframe.columns
    }
    for key, value in mapping.items():
        if key in STANDARD_PRODUCTION_FIELDS:
            source_by_field[key] = value
        elif value in STANDARD_PRODUCTION_FIELDS:
            source_by_field[value] = key

    missing_columns = [
        field
        for field in REQUIRED_PRODUCTION_FIELDS
        if source_by_field.get(field) not in dataframe.columns
    ]
    if missing_columns:
        raise ColumnMappingError(missing_columns)

    mapped_data: dict[str, Any] = {}
    for field in STANDARD_PRODUCTION_FIELDS:
        source_column = source_by_field.get(field)
        if source_column is None:
            mapped_data[field] = pd.Series(
                [None] * len(dataframe),
                index=dataframe.index,
                dtype=object,
            )
        else:
            mapped_data[field] = dataframe[source_column].copy()

    return pd.DataFrame(mapped_data, index=dataframe.index)
