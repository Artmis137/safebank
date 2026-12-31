import os

import redis

REDIS_URL = os.getenv("REDIS_URL", "redis://localhost:6379/0")
QUEUE = "events"

client = redis.Redis.from_url(REDIS_URL, decode_responses=True)
print(f"notification-service prêt (écoute '{QUEUE}')...", flush=True)

while True:
    _, message = client.blpop(QUEUE, timeout=0)
    print(f"Hello World! Event reçu : {message}", flush=True)
