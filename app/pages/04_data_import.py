"""Upload, map, validate, and import production data for the current tenant."""

import csv
from io import StringIO

import pandas as pd
import streamlit as st

from src.auth.authentication import AuthenticatedUserContext
from src.auth.permissions import Permission, has_permission
from src.database.connection import tenant_session
from src.database.repositories import get_products, get_production_lines
from src.ingestion.column_mapping import (
    ColumnMappingError,
    REQUIRED_PRODUCTION_FIELDS,
    STANDARD_PRODUCTION_FIELDS,
    apply_column_mapping,
)
from src.ingestion.file_parser import (
    FileParseError,
    build_file_preview,
    parse_file,
)
from src.ingestion.import_service import (
    DuplicateImportError,
    import_production_file,
)
from src.ingestion.validation import validate_production_data


user_context = st.session_state.get("iih_user_context")
if not isinstance(user_context, AuthenticatedUserContext):
    st.error("Veuillez vous connecter pour accéder à l’import.")
    st.stop()
if not has_permission(user_context.role, Permission.IMPORT_DATA):
    st.error("Votre rôle ne permet pas d’importer des données.")
    st.stop()

st.title("Import des données")
st.caption(
    "Les colonnes obligatoires sont signalées par « obligatoire »; "
    "shift_code est facultatif."
)

template_buffer = StringIO()
csv.writer(template_buffer, lineterminator="\n").writerow(
    STANDARD_PRODUCTION_FIELDS
)
st.download_button(
    "Télécharger le modèle CSV",
    data=template_buffer.getvalue().encode("utf-8-sig"),
    file_name="modele_import_production.csv",
    mime="text/csv",
)

uploaded_file = st.file_uploader(
    "Fichier de production (CSV ou XLSX)",
    type=["csv", "xlsx"],
)
if uploaded_file is None:
    st.info("Chargez un fichier pour afficher son aperçu et préparer l’import.")
    st.stop()

file_bytes = uploaded_file.getvalue()
try:
    parsed_file = parse_file(file_bytes, uploaded_file.name)
except FileParseError as error:
    st.error(str(error))
    st.stop()

preview = build_file_preview(parsed_file.dataframe, max_rows=5)
st.subheader("Aperçu du fichier")
st.write("Colonnes détectées :", ", ".join(preview["columns"]) or "Aucune")
metric_columns = st.columns(2)
metric_columns[0].metric("Nombre total de lignes", preview["total_rows"])
metric_columns[1].metric("Empreinte SHA-256", parsed_file.file_hash[:16] + "…")
if preview["preview"]:
    st.dataframe(pd.DataFrame(preview["preview"]), width="stretch", hide_index=True)
else:
    st.info("Le fichier ne contient aucune ligne de données.")

st.subheader("Types et valeurs manquantes")
preview_details = [
    {
        "Colonne": column,
        "Type détecté": preview["detected_types"][column],
        "Valeurs manquantes": preview["missing_values"][column],
    }
    for column in preview["columns"]
]
if preview_details:
    st.dataframe(pd.DataFrame(preview_details), width="stretch", hide_index=True)

st.subheader("Association des colonnes")
unmapped_label = "— Non associée —"
mapping: dict[str, str] = {}
mapping_columns = st.columns(2)
for index, standard_field in enumerate(STANDARD_PRODUCTION_FIELDS):
    is_required = standard_field in REQUIRED_PRODUCTION_FIELDS
    label = f"{standard_field} ({'obligatoire' if is_required else 'facultatif'})"
    options = [unmapped_label, *preview["columns"]]
    default_source = (
        standard_field if standard_field in preview["columns"] else unmapped_label
    )
    default_index = options.index(default_source)
    with mapping_columns[index % len(mapping_columns)]:
        selected_source = st.selectbox(
            label,
            options,
            index=default_index,
            key=f"upload_{parsed_file.file_hash[:10]}_{standard_field}",
        )
    if selected_source != unmapped_label:
        mapping[standard_field] = selected_source

if st.button("Valider les données", type="primary"):
    try:
        mapped_dataframe = apply_column_mapping(parsed_file.dataframe, mapping)
    except ColumnMappingError as error:
        st.session_state["iih_upload_validation"] = {
            "file_hash": parsed_file.file_hash,
            "mapping": mapping,
            "valid_rows": 0,
            "invalid_rows": len(parsed_file.dataframe),
            "duplicate_rows": 0,
            "errors": error.errors,
        }
    else:
        with tenant_session(user_context.organization_id) as session:
            line_codes = {
                line.code
                for line in get_production_lines(session)
                if line.status == "active"
            }
            product_codes = {
                product.code
                for product in get_products(session)
                if product.status == "active"
            }
        report = validate_production_data(
            mapped_dataframe,
            authorized_production_line_codes=line_codes,
            authorized_product_codes=product_codes,
        )
        errors = [error.model_dump() for error in report.errors]
        st.session_state["iih_upload_validation"] = {
            "file_hash": parsed_file.file_hash,
            "mapping": mapping,
            "valid_rows": len(report.valid_rows),
            "invalid_rows": len(report.rejected_rows),
            "duplicate_rows": sum(
                error.error_code == "E009" for error in report.errors
            ),
            "errors": errors,
        }

validation_state = st.session_state.get("iih_upload_validation")
if (
    validation_state is not None
    and validation_state["file_hash"] == parsed_file.file_hash
    and validation_state["mapping"] == mapping
):
    st.subheader("Résultat de la validation")
    total_rows = len(parsed_file.dataframe)
    summary_columns = st.columns(4)
    summary_columns[0].metric("Total", total_rows)
    summary_columns[1].metric("Valides", validation_state["valid_rows"])
    summary_columns[2].metric("Invalides", validation_state["invalid_rows"])
    summary_columns[3].metric("Doublons (E009)", validation_state["duplicate_rows"])

    error_rows = validation_state["errors"]
    if error_rows:
        st.dataframe(pd.DataFrame(error_rows), width="stretch", hide_index=True)
        error_csv = pd.DataFrame(error_rows).to_csv(
            index=False, encoding="utf-8-sig"
        )
        st.download_button(
            "Télécharger le rapport d’erreurs CSV",
            data=error_csv,
            file_name="rapport_erreurs_import.csv",
            mime="text/csv",
            key=f"download_import_errors_{parsed_file.file_hash[:10]}",
        )
    else:
        st.success("Toutes les lignes sont valides.")

    allow_partial = False
    if validation_state["invalid_rows"] > 0:
        allow_partial = st.checkbox(
            "Importer les lignes valides même si d’autres lignes sont rejetées "
            "(import partiel)",
            value=False,
        )

    st.warning(
        "La confirmation peut modifier les données historiques de cette "
        "organisation. Vérifiez le fichier, le mapping et les erreurs avant "
        "de continuer."
    )
    confirmed = st.checkbox(
        "J’ai vérifié le fichier et je confirme cet import.",
        key=f"confirm_import_{parsed_file.file_hash[:10]}",
    )
    if st.button("Confirmer l’import", disabled=not confirmed):
        try:
            result = import_production_file(
                organization_id=user_context.organization_id,
                uploaded_by=user_context.user_id,
                filename=parsed_file.filename,
                file_bytes=file_bytes,
                mapping=mapping,
                allow_partial=allow_partial,
            )
        except (DuplicateImportError, FileParseError) as error:
            st.error(str(error))
        else:
            result_columns = st.columns(4)
            result_columns[0].metric("Statut", result.status)
            result_columns[1].metric("Lignes totales", result.total_rows)
            result_columns[2].metric("Acceptées", result.accepted_rows)
            result_columns[3].metric("Rejetées", result.rejected_rows)
            if result.status == "completed":
                st.success(f"Import enregistré (lot {result.batch_id}).")
            else:
                st.error(f"Import refusé; aucun enregistrement ajouté (lot {result.batch_id}).")
            if result.errors:
                st.dataframe(
                    pd.DataFrame(
                        [error.model_dump() for error in result.errors]
                    ),
                    width="stretch",
                    hide_index=True,
                )
