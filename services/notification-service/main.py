"""notification-service : attend les événements de virement dans Redis et les affiche."""

import json
import os

import redis

REDIS_URL = os.getenv("REDIS_URL", "redis://localhost:6379/0")
QUEUE = "events"

MESSAGES = {
    "ACCEPTED": "virement effectué",
    "PENDING_REVIEW": "virement en attente de vérification",
    "REJECTED": "virement refusé par l'anti-fraude",
}


def format_notification(raw: str) -> str:
    event = json.loads(raw)
    return f"{MESSAGES[event['status']]} : {event['amount']} € ({event['transfer_id']})"


def main() -> None:
    # socket_timeout=None : on attend un événement aussi longtemps qu'il le faut
    client = redis.Redis.from_url(REDIS_URL, decode_responses=True, socket_timeout=None)
    print(f"notification-service prêt (écoute '{QUEUE}')...", flush=True)
    while True:
        _, raw = client.blpop(QUEUE, timeout=0)
        try:
            print(f"Notification : {format_notification(raw)}", flush=True)
        except (ValueError, KeyError, TypeError):
            print(f"Événement illisible ignoré : {raw}", flush=True)


if __name__ == "__main__":
    main()
