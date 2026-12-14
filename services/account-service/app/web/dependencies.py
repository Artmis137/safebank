"""Injection de dépendances FastAPI (l'équivalent de @Autowired en Spring).

Une seule instance de chaque repository vit tant que le processus tourne : un
redémarrage du pod efface les données, d'où PostgreSQL au Sprint 3.
Les tests remplacent les fonctions get_*_repository par des repositories neufs.
"""

from typing import Annotated

from fastapi import Depends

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


def get_transfer_service(accounts: AccountRepoDep, transfers: TransferRepoDep) -> TransferService:
    return TransferService(accounts, transfers)


AccountServiceDep = Annotated[AccountService, Depends(get_account_service)]
TransferServiceDep = Annotated[TransferService, Depends(get_transfer_service)]
