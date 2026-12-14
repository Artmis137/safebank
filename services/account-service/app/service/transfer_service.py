"""Règles métier des virements. Ne connaît pas HTTP : lève des exceptions métier."""

from decimal import Decimal
from uuid import UUID

from app.entity.account import Account
from app.entity.transfer import Transfer, TransferStatus
from app.exceptions import (
    AccountNotFoundError,
    InsufficientFundsError,
    InvalidAmountError,
    SameAccountTransferError,
)
from app.repository.account_repository import InMemoryAccountRepository
from app.repository.transfer_repository import InMemoryTransferRepository


class TransferService:
    def __init__(
        self,
        account_repository: InMemoryAccountRepository,
        transfer_repository: InMemoryTransferRepository,
    ) -> None:
        self._accounts = account_repository
        self._transfers = transfer_repository

    def transfer(self, from_id: UUID, to_id: UUID, amount: Decimal) -> Transfer:
        # Règle 1 : les deux comptes existent
        source = self._get_account(from_id)
        target = self._get_account(to_id)

        # Règle 2 : montant > 0 avec 2 décimales max (déjà vérifié par le DTO,
        # revérifié ici car le service peut être appelé sans passer par l'API)
        if amount <= 0 or amount.as_tuple().exponent < -2:
            raise InvalidAmountError(amount)

        # Règle 3 : comptes différents
        if from_id == to_id:
            raise SameAccountTransferError()

        # Règle 4 : solde suffisant
        if source.balance < amount:
            raise InsufficientFundsError(source.balance, amount)

        # Règles 5 et 6 (Sprint 2) : appel à fraud-service ICI, avant de bouger l'argent.

        source.balance -= amount
        target.balance += amount
        self._accounts.save(source)
        self._accounts.save(target)
        return self._transfers.save(
            Transfer(
                from_account_id=from_id,
                to_account_id=to_id,
                amount=amount,
                status=TransferStatus.ACCEPTED,
            )
        )

    def history(self, account_id: UUID) -> list[Transfer]:
        self._get_account(account_id)  # 404 si le compte n'existe pas
        return self._transfers.list_for_account(account_id)

    def _get_account(self, account_id: UUID) -> Account:
        account = self._accounts.get(account_id)
        if account is None:
            raise AccountNotFoundError(account_id)
        return account
