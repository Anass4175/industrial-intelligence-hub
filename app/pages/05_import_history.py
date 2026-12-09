"""Tenant-scoped import batch history and authorized cancellation."""

import pandas as pd
import streamlit as st

from src.auth.authentication import AuthenticatedUserContext
from src.auth.permissions import Permission, has_permission
from src.database.connection import tenant_session
from src.ingestion.import_service import (
    cancel_import_batch,
    get_batch_errors,
    list_import_batches,
)


user_context = st.session_state.get("iih_user_context")
if not isinstance(user_context, AuthenticatedUserContext):
    st.error("Veuillez vous connecter pour consulter l’historique des imports.")
    st.stop()

can_import = has_permission(user_context.role, Permission.IMPORT_DATA)
can_delete = has_permission(user_context.role, Permission.DELETE_IMPORT_BATCHES)
if not (can_import or can_delete):
    st.error("Votre rôle ne permet pas de consulter l’historique des imports.")
    st.stop()

st.title("Historique des imports")
with tenant_session(user_context.organization_id) as session:
    batches = [
        {
            "id": batch.id,
            "Fichier": batch.filename,
            "Statut": batch.status,
            "Date d’import": batch.uploaded_at.isoformat(timespec="seconds"),
            "Total": batch.total_rows,
            "Acceptées": batch.accepted_rows,
            "Rejetées": batch.rejected_rows,
        }
        for batch in list_import_batches(session)
    ]

if not batches:
    st.info("Aucun lot d’import n’est enregistré pour cette organisation.")
    st.stop()

st.dataframe(
    pd.DataFrame([{key: value for key, value in batch.items() if key != "id"} for batch in batches]),
    width="stretch",
    hide_index=True,
)

batch_by_id = {batch["id"]: batch for batch in batches}
selected_batch_id = st.selectbox(
    "Lot à consulter",
    list(batch_by_id),
    format_func=lambda batch_id: (
        f"{batch_by_id[batch_id]['Fichier']} — "
        f"{batch_by_id[batch_id]['Statut']} — "
        f"{batch_by_id[batch_id]['Date d’import']}"
    ),
)
selected_batch = batch_by_id[selected_batch_id]

with tenant_session(user_context.organization_id) as session:
    errors = [
        {
            "Ligne": error.row_number,
            "Colonne": error.column_name or "",
            "Code": error.error_code,
            "Détail": error.error_message,
        }
        for error in get_batch_errors(session, selected_batch_id)
    ]

st.subheader("Erreurs du lot sélectionné")
if errors:
    st.dataframe(pd.DataFrame(errors), width="stretch", hide_index=True)
else:
    st.info("Aucune erreur n’est enregistrée pour ce lot.")

if can_delete and selected_batch["Statut"] != "cancelled":
    confirmed = st.checkbox(
        "Je confirme l’annulation de ce lot et la suppression de ses "
        "enregistrements de production.",
        key=f"confirm_cancel_{selected_batch_id}",
    )
    if st.button("Annuler ce lot", disabled=not confirmed):
        cancel_import_batch(user_context.organization_id, selected_batch_id)
        st.success("Le lot a été annulé et ses enregistrements ont été supprimés.")
        st.rerun()
