#!/usr/bin/env bash
set -euo pipefail

# Résout la racine du dépôt quelle que soit la position d'exécution
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"
cd "$REPO_ROOT"

BRANCH="feature/redis-events"
REDIS_CONTAINER="safebank-redis"
REDIS_QUEUE="events"

echo "==> [1/5] Branche Git : $BRANCH"
CURRENT_BRANCH="$(git branch --show-current)"
if [[ "$CURRENT_BRANCH" != "$BRANCH" ]]; then
  if git show-ref --verify --quiet "refs/heads/$BRANCH"; then
    git checkout "$BRANCH"
  else
    git checkout -b "$BRANCH"
  fi
else
  echo "Déjà sur la branche $BRANCH."
fi

echo "==> [2/5] Redis via Docker ($REDIS_CONTAINER)"
if docker ps -a --format '{{.Names}}' | grep -Fxq "$REDIS_CONTAINER"; then
  if ! docker ps --format '{{.Names}}' | grep -Fxq "$REDIS_CONTAINER"; then
    docker start "$REDIS_CONTAINER" >/dev/null
  else
    echo "Conteneur $REDIS_CONTAINER déjà démarré."
  fi
else
  docker run -d --name "$REDIS_CONTAINER" -p 6379:6379 redis:7-alpine >/dev/null
fi

for i in {1..15}; do
  if docker exec "$REDIS_CONTAINER" redis-cli PING 2>/dev/null | grep -qx "PONG"; then
    echo "Redis prêt (PONG)."
    break
  fi
  if [[ "$i" -eq 15 ]]; then
    echo "ERREUR : Redis ne répond pas." >&2
    exit 1
  fi
  sleep 1
done

echo "==> [3/5] Test manuel de la liste Redis '$REDIS_QUEUE'"
docker exec "$REDIS_CONTAINER" redis-cli DEL "$REDIS_QUEUE" >/dev/null
docker exec "$REDIS_CONTAINER" redis-cli RPUSH "$REDIS_QUEUE" "hello world" >/dev/null
echo "Contenu avant BLPOP :"
docker exec "$REDIS_CONTAINER" redis-cli LRANGE "$REDIS_QUEUE" 0 -1
echo "Consommation BLPOP :"
docker exec "$REDIS_CONTAINER" redis-cli BLPOP "$REDIS_QUEUE" 2

echo "==> [4/5] Création de services/notification-service (récepteur minimal)"
NOTIF_DIR="$REPO_ROOT/services/notification-service"
mkdir -p "$NOTIF_DIR"
if [[ ! -f "$NOTIF_DIR/pyproject.toml" ]]; then
  (cd "$NOTIF_DIR" && uv init --python 3.12 --bare --vcs none --no-workspace --name notification-service)
fi
(cd "$NOTIF_DIR" && uv add redis)

cat > "$NOTIF_DIR/main.py" <<'EOF'
import os

import redis

REDIS_URL = os.getenv("REDIS_URL", "redis://localhost:6379/0")
QUEUE = "events"

client = redis.Redis.from_url(REDIS_URL, decode_responses=True)
print(f"notification-service prêt (écoute '{QUEUE}')...", flush=True)

while True:
    _, message = client.blpop(QUEUE, timeout=0)
    print(f"Hello World! Event reçu : {message}", flush=True)
EOF

echo "==> [5/5] Ajout de l'émetteur Redis dans services/account-service"
ACC_DIR="$REPO_ROOT/services/account-service"
(cd "$ACC_DIR" && uv add redis)

python3 - <<'PY'
from pathlib import Path

config_path = Path("services/account-service/app/config.py")
config_text = config_path.read_text(encoding="utf-8")
if "redis_url:" not in config_text:
    old = '    fraud_timeout_seconds: float = 2.0\n'
    new = (
        '    fraud_timeout_seconds: float = 2.0\n'
        '    redis_url: str = "redis://localhost:6379/0"\n'
    )
    if old not in config_text:
        raise SystemExit("ERREUR : motif introuvable dans app/config.py")
    config_path.write_text(config_text.replace(old, new, 1), encoding="utf-8")
    print("app/config.py mis à jour.")
else:
    print("app/config.py déjà configuré pour Redis.")

transfers_path = Path("services/account-service/app/web/transfers.py")
transfers_text = transfers_path.read_text(encoding="utf-8")
if "import redis" not in transfers_text:
    old_imports = (
        "from uuid import UUID\n"
        "\n"
        "from fastapi import APIRouter, status\n"
        "\n"
        "from app.dto.transfer import TransferCreate, TransferResponse\n"
    )
    new_imports = (
        "from uuid import UUID\n"
        "\n"
        "import redis\n"
        "from fastapi import APIRouter, status\n"
        "\n"
        "from app.config import get_settings\n"
        "from app.dto.transfer import TransferCreate, TransferResponse\n"
    )
    if old_imports not in transfers_text:
        raise SystemExit("ERREUR : bloc d'imports introuvable dans app/web/transfers.py")
    transfers_text = transfers_text.replace(old_imports, new_imports, 1)

if 'rpush("events"' not in transfers_text:
    old_block = (
        "    transfer = service.transfer(data.from_account_id, data.to_account_id, data.amount)\n"
        "    return TransferResponse.model_validate(transfer)\n"
    )
    new_block = (
        "    transfer = service.transfer(data.from_account_id, data.to_account_id, data.amount)\n"
        "    try:\n"
        "        client = redis.Redis.from_url(get_settings().redis_url, socket_connect_timeout=0.5)\n"
        '        client.rpush("events", "transfer ok")\n'
        "    except redis.RedisError:\n"
        "        pass\n"
        "    return TransferResponse.model_validate(transfer)\n"
    )
    if old_block not in transfers_text:
        raise SystemExit("ERREUR : bloc create_transfer introuvable dans app/web/transfers.py")
    transfers_text = transfers_text.replace(old_block, new_block, 1)
    transfers_path.write_text(transfers_text, encoding="utf-8")
    print("app/web/transfers.py mis à jour.")
else:
    print("app/web/transfers.py déjà configuré pour Redis.")
PY

echo ""
echo "✅ Setup terminé !"
echo "Prochaine étape : ./scripts/test_redis_events.sh"
echo "Puis pour commiter et pousser :"
echo "  git add services/notification-service services/account-service scripts/"
echo "  git commit -m \"feat: add minimal notification-service with Redis events\""
echo "  git push -u origin $BRANCH"
