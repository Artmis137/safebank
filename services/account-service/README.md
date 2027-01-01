# account-service

Microservice SafeBank des comptes et des virements. C'est le seul service exposé par la gateway.

## Organisation du code

| Couche | Rôle |
| --- | --- |
| `web/` | Routes FastAPI, traduction des erreurs métier en codes HTTP |
| `service/` | Règles métier des comptes et des virements |
| `repository/` | Accès aux données : en mémoire ou PostgreSQL |
| `client/` | Appel à `fraud-service`, événements Redis |
| `dto/` | Format des requêtes et des réponses |
| `entity/` | Objets métier `Account` et `Transfer` |

Un virement accepté fait le débit, le crédit et l'enregistrement dans une seule transaction PostgreSQL.

## Configuration

| Variable | Valeur par défaut | Rôle |
| --- | --- | --- |
| `FRAUD_SERVICE_URL` | `http://localhost:8001` | Adresse de `fraud-service` |
| `FRAUD_TIMEOUT_SECONDS` | `2.0` | Délai avant de renvoyer une erreur 503 |
| `DATABASE_URL` | vide | Connexion PostgreSQL ; vide = données en mémoire |
| `REDIS_URL` | `redis://localhost:6379/0` | File des événements |

## Lancer en local

```bash
uv sync
uv run uvicorn app.main:app --reload --port 8000
uv run pytest -v
```

Les routes et les codes HTTP sont décrits dans le [README principal](../../README.md).
