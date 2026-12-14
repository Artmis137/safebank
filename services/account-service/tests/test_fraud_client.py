"""Le vrai client REST : sans fraud-service lancé, il doit lever l'erreur de la règle 6."""

from decimal import Decimal

import pytest

from app.client.fraud_client import RestFraudClient
from app.exceptions import FraudServiceUnavailableError


def test_unreachable_fraud_service_raises():
    client = RestFraudClient("http://127.0.0.1:1", timeout_seconds=0.5)
    with pytest.raises(FraudServiceUnavailableError):
        client.score(Decimal("10"), Decimal("100"), 0, False)
