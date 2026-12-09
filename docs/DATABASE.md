# Conception Base de Données — IIH V1

## 1. SGBD & Rôles PostgreSQL
- **SGBD** : PostgreSQL (16 en Docker/CI, 19 en dev local port `5433`).
- **ORM / Migrations** : SQLAlchemy 2.0 (`psycopg` v3) + Alembic (`database/migrations/`).
- **Séparation des rôles** :
  - `iih_migrator` : propriétaire de la base, utilisé exclusivement par Alembic (`MIGRATION_DATABASE_URL`).
  - `iih_app` : rôle applicatif restreint (`NOBYPASSRLS`), utilisé par l'application (`DATABASE_URL`).

## 2. Schéma relationnel (11 tables)
- **Multi-tenant & Accès** : `organizations`, `users`, `memberships` (unique `organization_id + user_id`).
- **Référentiels par tenant** : `production_lines`, `products`, `shifts` (codes uniques par `organization_id`).
- **Ingestion** : `import_batches` (index unique partiel sur `(organization_id, file_hash)` hors lots annulés), `import_errors`.
- **Faits opérationnels** : `production_records`, `downtime_events`, `quality_records`.

## 3. Sécurité & Intégrité
- **Row-Level Security (RLS)** : activée sur les 9 tables liées aux organisations. Le contexte est injecté au début de chaque transaction via `set_config('app.current_organization_id', :org_id, true)` (`tenant_session`), évitant toute fuite sur le pool de connexions. Sans contexte, 0 ligne est accessible (*fail-closed*).
- **Clés étrangères composites** : `(organization_id, production_line_id)`, `(organization_id, product_id)`, etc. empêchent toute relation inter-entreprises au niveau SQL.
- **Horodatages** : stockés en UTC (`TIMESTAMPTZ`).
- **Index principaux** : `(organization_id, production_date)`, `(organization_id, production_line_id, production_date)`, `(organization_id, product_id)`.