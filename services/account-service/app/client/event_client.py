"""Publication des événements de virement dans Redis, lus par notification-service."""

import json
from typing import Protocol

import redis

from app.entity.transfer import Transfer

QUEUE = "events"


class EventClient(Protocol):
    def transfer_processed(self, transfer: Transfer) -> None: ...


class RedisEventClient:
    def __init__(self, url: str) -> None:
        self._redis = redis.Redis.from_url(url, socket_connect_timeout=0.5, socket_timeout=0.5)

    def transfer_processed(self, transfer: Transfer) -> None:
        event = {
            "transfer_id": str(transfer.id),
            "status": transfer.status.value,
            "amount": str(transfer.amount),
        }
        try:
            self._redis.rpush(QUEUE, json.dumps(event))
        except redis.RedisError:
            # Une notification perdue ne doit jamais faire échouer un virement déjà enregistré.
            pass
