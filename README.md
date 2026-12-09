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
