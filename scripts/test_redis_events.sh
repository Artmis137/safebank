#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"
cd "$REPO_ROOT"

REDIS_CONTAINER="safebank-redis"
REDIS_QUEUE="events"
LOG_NOTIF="/tmp/safebank_notification.log"
LOG_FRAUD="/tmp/safebank_fraud.log"
LOG_ACCOUNT="/tmp/safebank_account.log"

PIDS=()
cleanup() {
  for pid in "${PIDS[@]:-}"; do
    if [[ -n "$pid" ]]; then
      pkill -TERM -P "$pid" 2>/dev/null || true
      kill "$pid" 2>/dev/null || true
      wait "$pid" 2>/dev/null || true
    fi
  done
}
trap cleanup EXIT

wait_for_http() {
  local name="$1"
  local url="$2"
  for i in {1..30}; do
    if curl -sf "$url" >/dev/null 2>&1; then
      echo "  [OK] $name répond sur $url"
      return 0
    fi
    sleep 0.5
  done
  echo "  [ERREUR] $name ne répond pas sur $url" >&2
  return 1
}

echo "==> [1/5] Vérification de Redis ($REDIS_CONTAINER)"
if ! docker ps -a --format '{{.Names}}' | grep -Fxq "$REDIS_CONTAINER"; then
  echo "ERREUR : conteneur $REDIS_CONTAINER introuvable. Lance d'abord ./scripts/setup_redis_events.sh" >&2
  exit 1
fi
if ! docker ps --format '{{.Names}}' | grep -Fxq "$REDIS_CONTAINER"; then
  docker start "$REDIS_CONTAINER" >/dev/null
fi
PING_OUT="$(docker exec "$REDIS_CONTAINER" redis-cli PING)"
echo "  [OK] Redis PING -> $PING_OUT"
docker exec "$REDIS_CONTAINER" redis-cli DEL "$REDIS_QUEUE" >/dev/null

echo "==> [2/5] Tests pytest + lint ruff (account-service & fraud-service)"
(cd services/account-service && uv run pytest -q && uv run ruff check .)
(cd services/fraud-service && uv run pytest -q && uv run ruff check .)

echo "==> [3/5] Démarrage des 3 services en arrière-plan"
rm -f "$LOG_NOTIF" "$LOG_FRAUD" "$LOG_ACCOUNT"

uv --directory services/notification-service run python main.py >"$LOG_NOTIF" 2>&1 &
PIDS+=($!)

uv --directory services/fraud-service run uvicorn app.main:app --host 127.0.0.1 --port 8001 >"$LOG_FRAUD" 2>&1 &
PIDS+=($!)

uv --directory services/account-service run uvicorn app.main:app --host 127.0.0.1 --port 8000 >"$LOG_ACCOUNT" 2>&1 &
PIDS+=($!)

wait_for_http "fraud-service" "http://127.0.0.1:8001/health"
wait_for_http "account-service" "http://127.0.0.1:8000/health"

for i in {1..20}; do
  if [[ -f "$LOG_NOTIF" ]] && grep -q "notification-service prêt" "$LOG_NOTIF"; then
    echo "  [OK] notification-service à l'écoute sur '$REDIS_QUEUE'"
    break
  fi
  if [[ "$i" -eq 20 ]]; then
    echo "  [ERREUR] notification-service n'a pas démarré :" >&2
    cat "$LOG_NOTIF" >&2 || true
    exit 1
  fi
  sleep 0.5
done

echo "==> [4/5] Création de 2 comptes + POST /transfers"
ID_A="$(curl -sf -X POST http://127.0.0.1:8000/accounts \
  -H "Content-Type: application/json" \
  -d '{"owner": "Awa", "initial_balance": 500.00}' \
  | python3 -c "import sys, json; print(json.load(sys.stdin)['id'])")"

ID_B="$(curl -sf -X POST http://127.0.0.1:8000/accounts \
  -H "Content-Type: application/json" \
  -d '{"owner": "Moussa", "initial_balance": 100.00}' \
  | python3 -c "import sys, json; print(json.load(sys.stdin)['id'])")"

echo "  Compte A : $ID_A"
echo "  Compte B : $ID_B"

RESP_FILE="$(mktemp)"
HTTP_CODE="$(curl -s -o "$RESP_FILE" -w "%{http_code}" -X POST http://127.0.0.1:8000/transfers \
  -H "Content-Type: application/json" \
  -d "{\"from_account_id\": \"$ID_A\", \"to_account_id\": \"$ID_B\", \"amount\": 50.00}")"
BODY="$(cat "$RESP_FILE")"
rm -f "$RESP_FILE"

echo "  HTTP $HTTP_CODE -> $BODY"
if [[ "$HTTP_CODE" != "201" ]]; then
  echo "  [ERREUR] Code attendu : 201, reçu : $HTTP_CODE" >&2
  exit 1
fi

STATUS="$(echo "$BODY" | python3 -c "import sys, json; print(json.load(sys.stdin)['status'])")"
if [[ "$STATUS" != "ACCEPTED" ]]; then
  echo "  [ERREUR] Statut attendu : ACCEPTED, reçu : $STATUS" >&2
  exit 1
fi
echo "  [OK] Virement 201 ACCEPTED (account-service -> fraud-service)"

echo "==> [5/5] Vérification de la réception dans notification-service (via Redis)"
for i in {1..20}; do
  if grep -q "Hello World! Event reçu : transfer ok" "$LOG_NOTIF"; then
    echo "  [OK] Log notification-service :"
    cat "$LOG_NOTIF"
    echo ""
    echo "✅ TEST COMPLET RÉUSSI (Redis + notification-service + fraud-service + account-service)"
    exit 0
  fi
  sleep 0.25
done

echo "  [ERREUR] Événement non reçu dans notification-service. Log :" >&2
cat "$LOG_NOTIF" >&2
exit 1
