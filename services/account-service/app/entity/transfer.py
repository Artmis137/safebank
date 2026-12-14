"""Entité métier Transfer : un virement d'un compte vers un autre."""

from dataclasses import dataclass, field
from datetime import UTC, datetime
from decimal import Decimal
from enum import StrEnum
from uuid import UUID, uuid4


class TransferStatus(StrEnum):
    ACCEPTED = "ACCEPTED"  # exécuté : l'argent a bougé
    PENDING_REVIEW = "PENDING_REVIEW"  # fraud-service répond REVIEW, rien n'est débité
    REJECTED = "REJECTED"  # fraud-service répond BLOCK, rien n'est débité


@dataclass
class Transfer:
    from_account_id: UUID
    to_account_id: UUID
    amount: Decimal
    status: TransferStatus
    fraud_score: int | None = None
    id: UUID = field(default_factory=uuid4)
    created_at: datetime = field(default_factory=lambda: datetime.now(UTC))
