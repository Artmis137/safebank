# fraud-service

Microservice SafeBank qui calcule un score de risque pour chaque virement.
Il n'est jamais exposé à l'extérieur du cluster : seul `account-service` l'appelle.

## Règles anti-fraude v1 (version 0.2.0)

| Règle | Points |
|---|---|
| Montant > 1000 € | +40 |
| Montant > 80 % du solde | +20 |
| Plus de 3 virements émis en 10 minutes | +30 |
| Premier virement vers ce bénéficiaire | +20 |

Le score est plafonné à 100 : 0-39 `ALLOW`, 40-69 `REVIEW`, 70-100 `BLOCK`.

## API

- `GET /health` → `{"status": "ok"}`
- `POST /score`

```json
{"amount": "150.00", "balance": "1000.00", "recent_transfers": 0, "known_beneficiary": false}
```
→
```json
{"score": 20, "decision": "ALLOW", "reasons": ["premier virement vers ce bénéficiaire (+20)"]}
```

## Lancer en local

```bash
uv sync
uv run uvicorn app.main:app --reload --port 8001
uv run pytest -v
```
