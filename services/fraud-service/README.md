# fraud-service

Microservice SafeBank qui calcule un score de risque pour chaque virement.
Il n'est jamais exposé à l'extérieur du cluster : seul `account-service` l'appelle.

## Version actuelle : 0.1.0 (service minimal)

`POST /score` respecte déjà le contrat d'API, mais renvoie toujours `ALLOW` avec un score de 0.
Les règles anti-fraude v1 remplaceront `ScoreService.score()` sans changer le contrat.

## API

- `GET /health` → `{"status": "ok"}`
- `POST /score`

```json
{"amount": "150.00", "balance": "1000.00", "recent_transfers": 0, "known_beneficiary": false}
```
→
```json
{"score": 0, "decision": "ALLOW", "reasons": ["hello from fraud-service : règles v1 à venir"]}
```

## Lancer en local

```bash
uv sync
uv run uvicorn app.main:app --reload --port 8001
uv run pytest -v
```
