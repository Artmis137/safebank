"""DTO des virements : entrée de POST /transfers et réponses."""

from datetime import datetime
from decimal import Decimal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from app.entity.transfer import TransferStatus


class TransferCreate(BaseModel):
    """Corps de la requête POST /transfers.

    gt=0 et decimal_places=2 appliquent la règle 2 dès la validation :
    Pydantic renvoie alors un 422 avant même d'appeler le service.
    """

    from_account_id: UUID
    to_account_id: UUID
    amount: Decimal = Field(gt=0, max_digits=12, decimal_places=2, examples=["150.00"])


class TransferResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    from_account_id: UUID
    to_account_id: UUID
    amount: Decimal
    status: TransferStatus
    fraud_score: int | None
    created_at: datetime
