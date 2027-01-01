"""Faux clients pour les tests : ni fraud-service ni Redis à lancer."""

from decimal import Decimal

from app.client.fraud_client import FraudDecision, FraudResult
from app.entity.transfer import Transfer
from app.exceptions import FraudServiceUnavailableError


class FakeFraudClient:
    def __init__(self, decision: FraudDecision = FraudDecision.ALLOW, score: int = 0) -> None:
        self.decision = decision
        self.score_value = score
        self.available = True
        self.calls: list[dict] = []

    def score(
        self, amount: Decimal, balance: Decimal, recent_transfers: int, known_beneficiary: bool
    ) -> FraudResult:
        if not self.available:
            raise FraudServiceUnavailableError()
        self.calls.append(
            {
                "amount": amount,
                "balance": balance,
                "recent_transfers": recent_transfers,
                "known_beneficiary": known_beneficiary,
            }
        )
        return FraudResult(score=self.score_value, decision=self.decision, reasons=[])


class FakeEventClient:
    def __init__(self) -> None:
        self.sent: list[Transfer] = []

    def transfer_processed(self, transfer: Transfer) -> None:
        self.sent.append(transfer)
