"""Injection de dépendances FastAPI (l'équivalent de @Autowired en Spring).

En local (DATABASE_URL vide), on garde InMemoryAccountRepository : tous les tests
pytest tournent sans PostgreSQL. Dans Kubernetes, DATABASE_URL active automatiquement
PostgresAccountRepository et PostgresTransferRepository (persistance sur PVC).
"""

from typing import Annotated

from fastapi import Depends

from app.client.event_client import EventClient, RedisEventClient
from app.client.fraud_client import FraudClient, RestFraudClient
from app.config import get_settings
from app.repository.account_repository import InMemoryAccountRepository
from app.repository.postgres_account_repository import PostgresAccountRepository
from app.repository.postgres_transfer_repository import PostgresTransferRepository
from app.repository.transfer_repository import InMemoryTransferRepository
from app.service.account_service import AccountService
from app.service.transfer_service import TransferService

AccountRepository = InMemoryAccountRepository | PostgresAccountRepository
TransferRepository = InMemoryTransferRepository | PostgresTransferRepository

_account_repository: AccountRepository | None = None
_transfer_repository: TransferRepository | None = None


def get_account_repository() -> AccountRepository:
    global _account_repository
    if _account_repository is None:
        dsn = get_settings().database_url
        _account_repository = PostgresAccountRepository(dsn) if dsn else InMemoryAccountRepository()
    return _account_repository


def get_transfer_repository() -> TransferRepository:
    global _transfer_repository
    if _transfer_repository is None:
        dsn = get_settings().database_url
        _transfer_repository = (
            PostgresTransferRepository(dsn) if dsn else InMemoryTransferRepository()
        )
    return _transfer_repository


AccountRepoDep = Annotated[AccountRepository, Depends(get_account_repository)]
TransferRepoDep = Annotated[TransferRepository, Depends(get_transfer_repository)]


def get_account_service(accounts: AccountRepoDep) -> AccountService:
    return AccountService(accounts)


def get_fraud_client() -> FraudClient:
    settings = get_settings()
    return RestFraudClient(settings.fraud_service_url, settings.fraud_timeout_seconds)


def get_event_client() -> EventClient:
    return RedisEventClient(get_settings().redis_url)


FraudClientDep = Annotated[FraudClient, Depends(get_fraud_client)]
EventClientDep = Annotated[EventClient, Depends(get_event_client)]


def get_transfer_service(
    accounts: AccountRepoDep,
    transfers: TransferRepoDep,
    fraud: FraudClientDep,
    events: EventClientDep,
) -> TransferService:
    return TransferService(accounts, transfers, fraud, events)


AccountServiceDep = Annotated[AccountService, Depends(get_account_service)]
TransferServiceDep = Annotated[TransferService, Depends(get_transfer_service)]
