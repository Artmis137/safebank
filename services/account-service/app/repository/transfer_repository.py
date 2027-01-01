"""Virements en mémoire (local et tests). Dans le cluster : PostgresTransferRepository."""

from datetime import datetime
from uuid import UUID

from app.entity.account import Account
from app.entity.transfer import Transfer, TransferStatus


class InMemoryTransferRepository:
    def __init__(self) -> None:
        self._transfers: list[Transfer] = []

    def save(self, transfer: Transfer) -> Transfer:
        self._transfers.append(transfer)
        return transfer

    def execute(self, transfer: Transfer, source: Account, target: Account) -> Transfer:
        """Débite, crédite et enregistre le virement."""
        source.balance -= transfer.amount
        target.balance += transfer.amount
        return self.save(transfer)

    def list_for_account(self, account_id: UUID) -> list[Transfer]:
        """Virements émis ou reçus par le compte, du plus récent au plus ancien."""
        related = [t for t in self._transfers if account_id in (t.from_account_id, t.to_account_id)]
        return sorted(related, key=lambda t: t.created_at, reverse=True)

    def count_sent_since(self, account_id: UUID, since: datetime) -> int:
        """Nombre de virements émis par le compte depuis `since` (tous statuts)."""
        return sum(
            1 for t in self._transfers if t.from_account_id == account_id and t.created_at >= since
        )

    def has_accepted_transfer(self, from_id: UUID, to_id: UUID) -> bool:
        """Vrai si un virement accepté a déjà eu lieu de from_id vers to_id."""
        return any(
            t.from_account_id == from_id
            and t.to_account_id == to_id
            and t.status == TransferStatus.ACCEPTED
            for t in self._transfers
        )
