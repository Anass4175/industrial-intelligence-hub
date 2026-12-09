"""Tenant-scoped date and production-reference filters."""

from datetime import date
from typing import TypedDict
from uuid import UUID

import streamlit as st

from src.auth.authentication import AuthenticatedUserContext
from src.database.connection import tenant_session
from src.database.repositories import get_production_lines, get_products, get_shifts


class ProductionFilters(TypedDict):
    """Selected production filters returned by the shared filter component."""

    start_date: date | None
    end_date: date | None
    production_line_id: UUID | None
    product_id: UUID | None
    shift_id: UUID | None


def _render_date_input(label: str, key: str) -> date | None:
    selected_date = st.date_input(label, value=None, key=key)
    return selected_date if isinstance(selected_date, date) else None


def render_filters(
    user_context: AuthenticatedUserContext,
    *,
    include_product: bool = False,
    include_shift: bool = False,
    key_prefix: str = "filters",
) -> ProductionFilters:
    """Load tenant-owned reference options and render the requested filters."""
    with tenant_session(user_context.organization_id) as session:
        lines = [
            (line.id, f"{line.code} — {line.name}")
            for line in get_production_lines(session)
        ]
        products = [
            (product.id, f"{product.code} — {product.name}")
            for product in get_products(session)
        ]
        shifts = [
            (shift.id, f"{shift.code} — {shift.name}")
            for shift in get_shifts(session)
        ]

    date_columns = st.columns(2)
    with date_columns[0]:
        start_date = _render_date_input("Date de début", f"{key_prefix}_start")
    with date_columns[1]:
        end_date = _render_date_input("Date de fin", f"{key_prefix}_end")

    filter_options: list[tuple[str, list[tuple[UUID | None, str]]]] = [
        ("Ligne de production", [(None, "Toutes les lignes"), *lines])
    ]
    if include_product:
        filter_options.append(("Produit", [(None, "Tous les produits"), *products]))
    if include_shift:
        filter_options.append(("Équipe", [(None, "Toutes les équipes"), *shifts]))

    selector_columns = st.columns(len(filter_options))
    selected: dict[str, UUID | None] = {}
    filter_fields = {
        "Ligne de production": "production_line_id",
        "Produit": "product_id",
        "Équipe": "shift_id",
    }
    for column, (label, options) in zip(selector_columns, filter_options):
        labels_to_ids = {option_label: option_id for option_id, option_label in options}
        with column:
            selected_label = st.selectbox(
                label,
                list(labels_to_ids),
                key=f"{key_prefix}_{filter_fields[label]}",
            )
        selected[filter_fields[label]] = labels_to_ids[selected_label]

    return {
        "start_date": start_date,
        "end_date": end_date,
        "production_line_id": selected.get("production_line_id"),
        "product_id": selected.get("product_id"),
        "shift_id": selected.get("shift_id"),
    }
