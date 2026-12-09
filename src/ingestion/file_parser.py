"""Parse supported tabular uploads and build compact file previews."""

import hashlib
from dataclasses import dataclass
from datetime import date, datetime
from io import BytesIO, StringIO
from pathlib import Path
from typing import Any
from zipfile import BadZipFile

import pandas as pd
from openpyxl.utils.exceptions import InvalidFileException

from src.config.settings import settings


class FileParseError(ValueError):
    """An upload parsing error with an optional machine-readable code."""

    def __init__(self, message: str, code: str | None = None) -> None:
        super().__init__(message)
        self.code = code


@dataclass(frozen=True)
class ParsedFile:
    """Parsed tabular content and its original file metadata."""

    dataframe: pd.DataFrame
    file_hash: str
    filename: str


def _read_csv(file_bytes: bytes) -> pd.DataFrame:
    last_error: Exception | None = None
    for encoding in ("utf-8-sig", "cp1252", "latin-1"):
        try:
            text_content = file_bytes.decode(encoding)
        except UnicodeDecodeError as error:
            last_error = error
            continue

        try:
            return pd.read_csv(
                StringIO(text_content),
                sep=None,
                engine="python",
            )
        except (pd.errors.EmptyDataError, pd.errors.ParserError, ValueError) as error:
            last_error = error
            break

    raise FileParseError(
        "Le fichier CSV est vide ou ne peut pas être lu. Vérifiez son encodage "
        "et son séparateur."
    ) from last_error


def parse_file(file_bytes: bytes, filename: str | Path) -> ParsedFile:
    """Parse a CSV or XLSX upload after checking its extension and size."""
    file_name = Path(filename).name
    extension = Path(file_name).suffix.lower()
    if extension not in {".csv", ".xlsx"}:
        raise FileParseError(
            f"Le format '{extension or 'sans extension'}' n'est pas pris en charge "
            "(E010). Formats acceptés : CSV et XLSX.",
            code="E010",
        )

    max_size_bytes = settings.max_upload_size_mb * 1024 * 1024
    if len(file_bytes) > max_size_bytes:
        raise FileParseError(
            f"Le fichier dépasse la taille maximale autorisée de "
            f"{settings.max_upload_size_mb} Mo.",
            code="FILE_TOO_LARGE",
        )

    file_hash = hashlib.sha256(file_bytes).hexdigest()
    if extension == ".csv":
        dataframe = _read_csv(file_bytes)
    else:
        try:
            dataframe = pd.read_excel(
                BytesIO(file_bytes),
                engine="openpyxl",
            )
        except (BadZipFile, InvalidFileException, ValueError, OSError) as error:
            raise FileParseError(
                "Le fichier XLSX est invalide ou ne peut pas être lu."
            ) from error

    return ParsedFile(
        dataframe=dataframe,
        file_hash=file_hash,
        filename=file_name,
    )


def _preview_value(value: Any) -> Any:
    if pd.isna(value):
        return None
    if isinstance(value, (date, datetime, pd.Timestamp)):
        return value.isoformat()
    if hasattr(value, "item"):
        return value.item()
    return value


def build_file_preview(
    dataframe: pd.DataFrame, max_rows: int = 5
) -> dict[str, Any]:
    """Return column names, sample rows, detected dtypes, and missing counts."""
    if max_rows < 0:
        raise ValueError("max_rows ne peut pas être négatif.")

    preview_rows = [
        {
            str(column): _preview_value(value)
            for column, value in row.items()
        }
        for row in dataframe.head(max_rows).to_dict(orient="records")
    ]
    return {
        "columns": [str(column) for column in dataframe.columns],
        "preview": preview_rows,
        "total_rows": len(dataframe),
        "detected_types": {
            str(column): str(dtype)
            for column, dtype in dataframe.dtypes.items()
        },
        "missing_values": {
            str(column): int(dataframe[column].isna().sum())
            for column in dataframe.columns
        },
    }
