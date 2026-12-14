"""Client vers fraud-service (REST pour l'instant, gRPC au Sprint 4).

TransferService dépend du Protocol FraudClient, pas de httpx : on peut donc
le tester avec un faux client, et ajouter un client gRPC sans toucher au service.
"""

from dataclasses import dataclass
from decimal import Decimal
from enum import StrEnum
from typing import Protocol

import httpx

from app.exceptions import FraudServiceUnavailableError


class FraudDecision(StrEnum):
    ALLOW = "ALLOW"
    REVIEW = "REVIEW"
    BLOCK = "BLOCK"


@dataclass(frozen=True)
class FraudResult:
    score: int
    decision: FraudDecision
    reasons: list[str]


class FraudClient(Protocol):
    def score(
        self, amount: Decimal, balance: Decimal, recent_transfers: int, known_beneficiary: bool
    ) -> FraudResult: ...


class RestFraudClient:
    def __init__(self, base_url: str, timeout_seconds: float) -> None:
        self._url = f"{base_url.rstrip('/')}/score"
        self._timeout = timeout_seconds

    def score(
        self, amount: Decimal, balance: Decimal, recent_transfers: int, known_beneficiary: bool
    ) -> FraudResult:
        payload = {
            # Montants envoyés en chaîne : jamais de float pour de l'argent
            "amount": str(amount),
            "balance": str(balance),
            "recent_transfers": recent_transfers,
            "known_beneficiary": known_beneficiary,
        }
        try:
            response = httpx.post(self._url, json=payload, timeout=self._timeout)
            response.raise_for_status()
            body = response.json()
            return FraudResult(
                score=body["score"],
                decision=FraudDecision(body["decision"]),
                reasons=body["reasons"],
            )
        except (httpx.HTTPError, KeyError, ValueError) as exc:
            # Règle 6 : service injoignable, trop lent, en erreur ou réponse illisible
            raise FraudServiceUnavailableError() from exc
