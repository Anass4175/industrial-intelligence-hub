"""Streamlit entry point and permission-filtered application navigation."""

import sys
from pathlib import Path

PROJECT_ROOT = str(Path(__file__).resolve().parent.parent)
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

import streamlit as st

from app.components.sidebar import render_sidebar
from src.auth.authentication import (
    AuthenticationError,
    AuthenticatedUserContext,
    authenticate_development_user,
)
from src.auth.permissions import Permission, has_permission
from src.config.settings import settings


st.set_page_config(page_title="Industrial Intelligence Hub", layout="wide")


def _render_login() -> None:
    st.title("Industrial Intelligence Hub")
    st.subheader("Connexion")

    if settings.auth_mode.casefold() != "development":
        st.error(
            "Aucun fournisseur de connexion n'est configuré pour ce mode "
            "d'authentification."
        )
        return

    st.info(
        "Connexion de développement sans mot de passe. "
        "Utilisez l'un des comptes de démonstration."
    )
    with st.form("development_login"):
        account = st.selectbox(
            "Compte de démonstration",
            [
                "admin@atlas.local",
                "prod@maghreb.local",
                "Autre adresse e-mail",
            ],
        )
        email = (
            st.text_input("Adresse e-mail")
            if account == "Autre adresse e-mail"
            else account
        )
        submitted = st.form_submit_button("Se connecter", type="primary")

    if submitted:
        try:
            st.session_state["iih_user_context"] = (
                authenticate_development_user(email)
            )
            st.rerun()
        except AuthenticationError as error:
            st.error(str(error))


user_context = st.session_state.get("iih_user_context")
if not isinstance(user_context, AuthenticatedUserContext):
    _render_login()
    st.stop()

render_sidebar(user_context)

pages: list[st.Page] = []
if has_permission(user_context.role, Permission.VIEW_PRODUCTION_KPIS) or has_permission(
    user_context.role, Permission.VIEW_QUALITY_KPIS
):
    pages.append(
        st.Page(
            "pages/01_overview.py",
            title="Vue d’ensemble",
            icon=":material/dashboard:",
            default=True,
        )
    )
if has_permission(user_context.role, Permission.VIEW_PRODUCTION_KPIS):
    pages.append(
        st.Page(
            "pages/02_production.py",
            title="Production",
            icon=":material/factory:",
        )
    )
if has_permission(user_context.role, Permission.VIEW_QUALITY_KPIS):
    pages.append(
        st.Page(
            "pages/03_quality.py",
            title="Qualité",
            icon=":material/verified:",
        )
    )
if has_permission(user_context.role, Permission.IMPORT_DATA):
    pages.append(
        st.Page(
            "pages/04_data_import.py",
            title="Import des données",
            icon=":material/upload_file:",
        )
    )
if has_permission(
    user_context.role, Permission.IMPORT_DATA
) or has_permission(user_context.role, Permission.DELETE_IMPORT_BATCHES):
    pages.append(
        st.Page(
            "pages/05_import_history.py",
            title="Historique des imports",
            icon=":material/history:",
        )
    )
pages.append(
    st.Page(
        "pages/06_settings.py",
        title="Paramètres",
        icon=":material/settings:",
    )
)

if not pages:
    st.info("Aucune page d’analyse n’est autorisée pour ce rôle.")
    st.stop()

navigation = st.navigation(pages, position="sidebar")
navigation.run()
