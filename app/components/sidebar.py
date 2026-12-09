"""Authenticated-user sidebar and shared application styling."""

import streamlit as st

from src.auth.authentication import AuthenticatedUserContext


def render_sidebar(user_context: AuthenticatedUserContext) -> None:
    """Display tenant identity, signed-in user, role, and logout action."""
    st.markdown(
        """
        <style>
        [data-testid="stSidebar"] {
            background-color: #0F172A;
        }
        [data-testid="stSidebar"] * {
            color: #F8FAFC;
        }
        [data-testid="stAppViewContainer"] {
            background-color: #F8FAFC;
        }
        [data-testid="stSidebar"] [data-testid="stButton"] button {
            border-color: #334155;
            background-color: #1E293B;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )
    with st.sidebar:
        st.markdown("### Industrial Intelligence Hub")
        st.markdown(f"**Organisation**  \n{user_context.organization_name}")
        st.markdown(f"**Utilisateur**  \n{user_context.full_name}")
        st.markdown(f"**Rôle**  \n{user_context.role.value.replace('_', ' ').title()}")
        st.divider()
        if st.button("Se déconnecter", use_container_width=True):
            st.session_state.pop("iih_user_context", None)
            st.rerun()
