# Architecture Technique — Industrial Intelligence Hub (IIH V1)

## 1. Principes directeurs
- **Monolithe modulaire** : séparation stricte entre la couche présentation (`app/`) et la logique métier (`src/`).
- **Aucune logique métier dans Streamlit** : les pages `app/pages/` appellent uniquement les services et repositories de `src/`.
- **Multi-tenancy natif** : isolation applicative (RBAC) complétée par une isolation PostgreSQL par *Row-Level Security* (RLS).

## 2. Couches logiques
- **Configuration (`src/config/`)** : chargement des variables d'environnement via `.env` (`settings.py`), sans secrets en dur.
- **Authentification & RBAC (`src/auth/`)** : résolution de l'utilisateur et de son adhésion active (`AuthenticatedUserContext`), matrice de permissions (§4.2 du SRS).
- **Persistance (`src/database/`)** : SQLAlchemy 2.0, migrations Alembic (`database/migrations/`), session scopée par tenant (`tenant_session`), repositories filtrés.
- **Ingestion & Nettoyage (`src/ingestion/`, `src/cleaning/`)** : parsing CSV/XLSX, hash SHA-256, aperçu, mapping de colonnes, normalisation, validation (`E001`–`E010`) et import atomique par lot (`import_batches`).
- **Moteur KPI & Analytics (`src/kpi_engine/`, `src/analytics/`)** : calcul déterministe du TRS/OEE, taux de rebut et analyses Pareto (arrêts et défauts).
- **Reporting (`src/reporting/`)** : génération en mémoire d'exports Excel (5 onglets via `openpyxl`) et PDF (`reportlab`).
- **Présentation (`app/`)** : interface Streamlit en français (6 pages, composants réutilisables, graphiques Plotly).

## 3. Infrastructure & DevOps
- **Conteneurisation** : `Dockerfile` (Python 3.13 slim, utilisateur non-root `appuser`) + `docker-compose.yml` (`db` PostgreSQL 16 + `app` Streamlit).
- **CI/CD** : `.github/workflows/ci.yml` exécute Ruff, `alembic upgrade head` et la suite Pytest (74 tests) sur un service PostgreSQL 16 à chaque push/PR.
- **Performance (jeu de référence 100 000 lignes)** :
  - Validation d'import : `3,877 s` (cible `< 10 s`)
  - Chargement complet 100k : `3,521 s` (cible `< 5 s`)
  - Chargement filtré (date + ligne) : `0,040 s` (cible `< 5 s`)