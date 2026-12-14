"""Faux client anti-fraude pour les tests : on choisit la décision renvoyée."""

from decimal import Decimal

from app.client.fraud_client import FraudDecision, FraudResult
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
