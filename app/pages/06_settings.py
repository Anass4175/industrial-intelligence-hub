"""Organization settings and tenant-owned production references."""

import pandas as pd
import streamlit as st

from src.auth.authentication import AuthenticatedUserContext
from src.auth.permissions import Permission, has_permission
from src.database.connection import tenant_session
from src.database.repositories import (
    create_product,
    create_production_line,
    get_organization,
    get_products,
    get_production_lines,
)


user_context = st.session_state.get("iih_user_context")
if not isinstance(user_context, AuthenticatedUserContext):
    st.error("Veuillez vous connecter pour consulter les paramètres.")
    st.stop()

st.title("Paramètres de l’organisation")
with tenant_session(user_context.organization_id) as session:
    organization = get_organization(session, user_context.organization_id)
    organization_details = (
        {
            "Nom": organization.name,
            "Slug": organization.slug,
            "Fuseau horaire": organization.timezone,
            "Statut": organization.status,
        }
        if organization is not None
        else None
    )

if organization_details is None:
    st.error("L’organisation associée à cette session est introuvable.")
    st.stop()

st.subheader("Organisation")
st.dataframe(
    pd.DataFrame([organization_details]),
    width="stretch",
    hide_index=True,
)

can_manage = has_permission(
    user_context.role, Permission.MANAGE_PRODUCTION_LINES
)
if can_manage:
    st.subheader("Créer une ligne de production ou un produit")
    line_column, product_column = st.columns(2)
    with line_column:
        with st.form("create_production_line", clear_on_submit=True):
            st.markdown("#### Nouvelle ligne")
            line_code = st.text_input("Code de la ligne")
            line_name = st.text_input("Nom de la ligne")
            line_description = st.text_area("Description (facultative)")
            create_line = st.form_submit_button("Créer la ligne")
        if create_line:
            try:
                with tenant_session(user_context.organization_id) as session:
                    created_line = create_production_line(
                        session,
                        user_context.organization_id,
                        line_code,
                        line_name,
                        line_description,
                    )
                    created_line_code = created_line.code
                st.success(f"Ligne « {created_line_code} » créée.")
            except ValueError as error:
                st.error(str(error))

    with product_column:
        with st.form("create_product", clear_on_submit=True):
            st.markdown("#### Nouveau produit")
            product_code = st.text_input("Code du produit")
            product_name = st.text_input("Nom du produit")
            ideal_cycle_time = st.number_input(
                "Temps de cycle idéal (secondes)",
                min_value=0.0,
                value=1.0,
                step=0.1,
            )
            unit_of_measure = st.text_input("Unité de mesure", value="piece")
            create_new_product = st.form_submit_button("Créer le produit")
        if create_new_product:
            try:
                with tenant_session(user_context.organization_id) as session:
                    created_product = create_product(
                        session,
                        user_context.organization_id,
                        product_code,
                        product_name,
                        ideal_cycle_time,
                        unit_of_measure,
                    )
                    created_product_code = created_product.code
                st.success(f"Produit « {created_product_code} » créé.")
            except ValueError as error:
                st.error(str(error))
else:
    st.info("Votre rôle permet la consultation, mais pas la création de références.")

with tenant_session(user_context.organization_id) as session:
    line_rows = [
        {
            "Code": line.code,
            "Nom": line.name,
            "Statut": line.status,
            "Description": line.description or "",
        }
        for line in get_production_lines(session)
    ]
    product_rows = [
        {
            "Code": product.code,
            "Nom": product.name,
            "Temps de cycle idéal (s)": float(product.ideal_cycle_time_seconds),
            "Unité": product.unit_of_measure,
            "Statut": product.status,
        }
        for product in get_products(session)
    ]

st.subheader("Lignes de production")
if line_rows:
    st.dataframe(pd.DataFrame(line_rows), width="stretch", hide_index=True)
else:
    st.info("Aucune ligne de production n’est enregistrée.")

st.subheader("Produits")
if product_rows:
    st.dataframe(pd.DataFrame(product_rows), width="stretch", hide_index=True)
else:
    st.info("Aucun produit n’est enregistré.")
