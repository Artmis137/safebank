"""Règles métier des virements. Ne connaît pas HTTP : lève des exceptions métier."""

from datetime import UTC, datetime, timedelta
from decimal import Decimal
from uuid import UUID

from app.client.fraud_client import FraudClient, FraudDecision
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

RECENT_WINDOW = timedelta(minutes=10)

# Règle 5 : décision de fraud-service → statut du virement
STATUS_BY_DECISION = {
    FraudDecision.ALLOW: TransferStatus.ACCEPTED,
    FraudDecision.REVIEW: TransferStatus.PENDING_REVIEW,
    FraudDecision.BLOCK: TransferStatus.REJECTED,
}


class TransferService:
    def __init__(
        self,
        account_repository: InMemoryAccountRepository,
        transfer_repository: InMemoryTransferRepository,
        fraud_client: FraudClient,
    ) -> None:
        self._accounts = account_repository
        self._transfers = transfer_repository
        self._fraud = fraud_client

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

        # Règles 5 et 6 : fraud-service décide. S'il est injoignable, le client lève
        # FraudServiceUnavailableError (503) AVANT tout mouvement d'argent.
        result = self._fraud.score(
            amount=amount,
            balance=source.balance,
            recent_transfers=self._transfers.count_sent_since(
                from_id, datetime.now(UTC) - RECENT_WINDOW
            ),
            known_beneficiary=self._transfers.has_accepted_transfer(from_id, to_id),
        )
        status = STATUS_BY_DECISION[result.decision]

        # Seul un virement ACCEPTED débite et crédite. REVIEW et BLOCK sont
        # enregistrés (historique, comptage des virements récents) sans bouger l'argent.
        if status == TransferStatus.ACCEPTED:
            source.balance -= amount
            target.balance += amount
            self._accounts.save(source)
            self._accounts.save(target)

        return self._transfers.save(
            Transfer(
                from_account_id=from_id,
                to_account_id=to_id,
                amount=amount,
                status=status,
                fraud_score=result.score,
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
