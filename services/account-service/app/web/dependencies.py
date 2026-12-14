"""Injection de dépendances FastAPI (l'équivalent de @Autowired en Spring).

Une seule instance de chaque repository vit tant que le processus tourne : un
redémarrage du pod efface les données, d'où PostgreSQL au Sprint 3.
Les tests remplacent get_*_repository par des repositories neufs
et get_fraud_client par un faux client (pas besoin de lancer fraud-service).
"""

from typing import Annotated

from fastapi import Depends

from app.client.fraud_client import FraudClient, RestFraudClient
from app.config import get_settings
from app.repository.account_repository import InMemoryAccountRepository
from app.repository.transfer_repository import InMemoryTransferRepository
from app.service.account_service import AccountService
from app.service.transfer_service import TransferService

_account_repository = InMemoryAccountRepository()
_transfer_repository = InMemoryTransferRepository()


def get_account_repository() -> InMemoryAccountRepository:
    return _account_repository


def get_transfer_repository() -> InMemoryTransferRepository:
    return _transfer_repository


AccountRepoDep = Annotated[InMemoryAccountRepository, Depends(get_account_repository)]
TransferRepoDep = Annotated[InMemoryTransferRepository, Depends(get_transfer_repository)]


def get_account_service(accounts: AccountRepoDep) -> AccountService:
    return AccountService(accounts)


def get_fraud_client() -> FraudClient:
    settings = get_settings()
    return RestFraudClient(settings.fraud_service_url, settings.fraud_timeout_seconds)


FraudClientDep = Annotated[FraudClient, Depends(get_fraud_client)]


def get_transfer_service(
    accounts: AccountRepoDep, transfers: TransferRepoDep, fraud: FraudClientDep
) -> TransferService:
    return TransferService(accounts, transfers, fraud)


AccountServiceDep = Annotated[AccountService, Depends(get_account_service)]
TransferServiceDep = Annotated[TransferService, Depends(get_transfer_service)]
