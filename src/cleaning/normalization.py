"""Normalize common date, numeric, and text values from imports."""

import math
from datetime import date, datetime
from decimal import Decimal, InvalidOperation

import pandas as pd


def normalize_code(value: object) -> str:
    """Strip surrounding whitespace and return an empty string for missing codes."""
    if value is None or pd.isna(value):
        return ""
    return str(value).strip()


def normalize_date(value: object) -> date:
    """Parse common ISO and day-first date representations."""
    if value is None or pd.isna(value):
        raise ValueError("La date est manquante.")
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value

    text_value = normalize_code(value)
    if not text_value:
        raise ValueError("La date est manquante.")

    try:
        return datetime.fromisoformat(text_value).date()
    except ValueError:
        pass

    for date_format in (
        "%d/%m/%Y",
        "%d/%m/%y",
        "%Y/%m/%d",
        "%d-%m-%Y",
        "%d.%m.%Y",
        "%m/%d/%Y",
    ):
        try:
            return datetime.strptime(text_value, date_format).date()
        except ValueError:
            continue
    raise ValueError(f"Format de date non reconnu : {text_value!r}.")


def _parse_decimal(value: object) -> Decimal:
    if value is None or pd.isna(value):
        raise ValueError("La valeur numérique est manquante.")
    if isinstance(value, bool):
        raise ValueError("Une valeur booléenne n'est pas un nombre valide.")
    if isinstance(value, Decimal):
        number = value
    else:
        text_value = str(value).strip().replace("\u00a0", "").replace(" ", "")
        if "," in text_value and "." in text_value:
            if text_value.rfind(",") > text_value.rfind("."):
                text_value = text_value.replace(".", "").replace(",", ".")
            else:
                text_value = text_value.replace(",", "")
        else:
            text_value = text_value.replace(",", ".")
        try:
            number = Decimal(text_value)
        except InvalidOperation as error:
            raise ValueError(f"Valeur numérique invalide : {value!r}.") from error

    if not number.is_finite():
        raise ValueError(f"Valeur numérique non finie : {value!r}.")
    return number


def normalize_number(value: object) -> float:
    """Parse a number with either a point or decimal comma."""
    return float(_parse_decimal(value))


def normalize_integer(value: object) -> int:
    """Parse an integer, accepting decimal notation only when it is integral."""
    number = _parse_decimal(value)
    if number != number.to_integral_value():
        raise ValueError(f"La valeur doit être un nombre entier : {value!r}.")
    return int(number)
