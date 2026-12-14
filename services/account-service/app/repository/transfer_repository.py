"""Accès aux données des virements (en mémoire, PostgreSQL au Sprint 3)."""

from uuid import UUID

from app.entity.transfer import Transfer


class InMemoryTransferRepository:
    def __init__(self) -> None:
        self._transfers: list[Transfer] = []

    def save(self, transfer: Transfer) -> Transfer:
        self._transfers.append(transfer)
        return transfer

    def list_for_account(self, account_id: UUID) -> list[Transfer]:
        """Virements émis ou reçus par le compte, du plus récent au plus ancien."""
        related = [t for t in self._transfers if account_id in (t.from_account_id, t.to_account_id)]
        return sorted(related, key=lambda t: t.created_at, reverse=True)
