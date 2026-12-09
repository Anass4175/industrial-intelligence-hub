# Industrial Intelligence Hub (IIH)

## Installation locale

Prérequis : Python 3 et PostgreSQL disponible sur `localhost:5433`, avec la base
`iih` et l'utilisateur applicatif `iih_app`.

1. Créez et activez un environnement virtuel :

   ```powershell
   python -m venv .venv
   .\.venv\Scripts\Activate.ps1
   ```

2. Installez les dépendances épinglées :

   ```powershell
   python -m pip install -r requirements.txt
   ```

3. Copiez `.env.example` vers `.env` et renseignez les identifiants locaux.
   `.env` ne doit pas être ajouté à Git.

## Test d'intégration de la base

Avec PostgreSQL lancé et la base/configuration locale prêtes, exécutez :

```powershell
pytest tests/integration/test_db_connection.py -v
```

Le test vérifie la connexion configurée et confirme que PostgreSQL renvoie
l'utilisateur `iih_app` et la base `iih`.

## Migrations Alembic

La configuration Alembic se trouve à la racine du projet. Elle utilise
`MIGRATION_DATABASE_URL` depuis `.env`, avec le rôle `iih_migrator`, distinct
du rôle applicatif.

Pour consulter l'état des migrations et les révisions disponibles :

```powershell
alembic current
alembic heads
```

Appliquez les migrations avant d'exécuter l'application ou les tests :

```powershell
alembic upgrade head
```

## Données synthétiques de développement

Après avoir appliqué les migrations, créez les deux organisations de
démonstration et leurs données de production avec :

```powershell
python -m database.seed.dev_seed
```

La commande utilise `MIGRATION_DATABASE_URL`, peut être relancée sans dupliquer
les données et refuse de s'exécuter lorsque `APP_ENV=production`.

## Moteur KPI de production

Le module pur `src.kpi_engine` expose `ProductionKPIInput`,
`calculate_production_kpis` et `aggregate_production_kpis`. Il valide les
données de production et calcule les pourcentages de disponibilité, performance,
qualité et TRS sans dépendre de SQLAlchemy ni de Streamlit.

## Analyses de production

Les fonctions de `src.database.repositories` prennent une session issue de
`tenant_session` et proposent des filtres par période et ligne. La fonction
`src.analytics.production_analytics.analyze_production_period` retourne les
KPI agrégés et un Pareto des durées d'arrêt par catégorie. Le taux de rebut est
disponible via `src.kpi_engine.quality.calculate_rejection_rate`.

## Ingestion CSV/XLSX

`src.ingestion.file_parser.parse_file` accepte les octets et le nom du fichier,
vérifie le format et la taille, puis retourne le DataFrame et son empreinte
SHA-256. `apply_column_mapping` associe les en-têtes du fichier aux champs
standard de production; `validate_production_data` retourne les lignes
normalisées et les erreurs structurées avant tout traitement ultérieur.

Les fichiers validés peuvent être enregistrés de manière transactionnelle avec
`src.ingestion.import_service.import_production_file`. Les lots et erreurs
restent filtrés par tenant; un lot annulé peut être réimporté.

## Authentification et permissions

`src.auth.permissions` expose les rôles et permissions RBAC du SRS ainsi que
`has_permission` et `require_permission`. Le mode de connexion local
`src.auth.authentication.authenticate_development_user` est réservé à
`AUTH_MODE=development` hors production; il exige un utilisateur, une adhésion
et une organisation actifs. Les événements d'authentification sont journalisés
sans inclure d'identifiants secrets.

## Exports Excel et PDF

`src.reporting.export_production_excel` génère un classeur XLSX avec les
feuilles de synthèse, production, arrêts, qualité et définitions des KPI.
`src.reporting.export_production_pdf` génère le rapport PDF correspondant.
Les deux exports exigent la permission `EXPORT_REPORTS` et utilisent le
contexte de session RLS de l'organisation authentifiée.

## Interface Streamlit

L'interface en français utilise l'authentification de développement et les
comptes de démonstration créés par le seed. Après avoir appliqué les migrations
et chargé les données synthétiques, lancez-la avec :

```powershell
streamlit run app/main.py
```

Les pages Vue d’ensemble, Production, Qualité, Import des données et Historique
des imports sont filtrées selon les permissions du rôle connecté. Les
Paramètres de l’organisation sont consultables par les utilisateurs connectés;
la création de lignes et de produits requiert `MANAGE_PRODUCTION_LINES`. La vue
d’ensemble propose les exports Excel et PDF lorsque le rôle possède la
permission `EXPORT_REPORTS`.

## Exécution avec Docker Compose

Docker Compose démarre PostgreSQL 16 sur le port hôte `5434` et l’application
Streamlit sur `8501`. Les identifiants définis dans `docker-compose.yml` et
`database/docker-init/01-init-roles.sql` sont réservés au développement local;
ne les réutilisez pas dans un environnement partagé ou de production.

Construisez et démarrez les services avec :

```powershell
docker compose up --build
```

Ouvrez ensuite <http://localhost:8501>. Le service applicatif attend que
PostgreSQL soit sain, applique les migrations Alembic, puis lance Streamlit.
Pour charger les données synthétiques dans la base du conteneur :

```powershell
docker compose exec app python -m database.seed.dev_seed
```

Les données PostgreSQL sont conservées dans le volume `postgres_data`.
