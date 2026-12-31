"""Routes REST des virements. Aucune règle métier ici."""

from uuid import UUID

import redis
from fastapi import APIRouter, status

from app.config import get_settings
from app.dto.transfer import TransferCreate, TransferResponse
from app.web.dependencies import TransferServiceDep

router = APIRouter(tags=["transfers"])


@router.post("/transfers", response_model=TransferResponse, status_code=status.HTTP_201_CREATED)
def create_transfer(data: TransferCreate, service: TransferServiceDep) -> TransferResponse:
    """Effectue un virement après contrôle anti-fraude.

    201 avec le statut ACCEPTED, PENDING_REVIEW ou REJECTED ; 404 si un compte n'existe pas ;
    422 si une règle est violée ; 503 si fraud-service est indisponible.
    """
    transfer = service.transfer(data.from_account_id, data.to_account_id, data.amount)
    try:
        client = redis.Redis.from_url(get_settings().redis_url, socket_connect_timeout=0.5)
        client.rpush("events", "transfer ok")
    except redis.RedisError:
        pass
    return TransferResponse.model_validate(transfer)


@router.get("/accounts/{account_id}/transfers", response_model=list[TransferResponse])
def list_transfers(account_id: UUID, service: TransferServiceDep) -> list[TransferResponse]:
    """Historique des virements émis et reçus par un compte, du plus récent au plus ancien."""
    return [TransferResponse.model_validate(t) for t in service.history(account_id)]
