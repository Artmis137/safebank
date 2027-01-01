import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.repository.account_repository import InMemoryAccountRepository
from app.repository.transfer_repository import InMemoryTransferRepository
from app.web.dependencies import (
    get_account_repository,
    get_event_client,
    get_fraud_client,
    get_transfer_repository,
)
from tests.fakes import FakeEventClient, FakeFraudClient


@pytest.fixture
def fraud():
    """Faux fraud-service : ALLOW par défaut, modifiable dans chaque test."""
    return FakeFraudClient()


@pytest.fixture
def client(fraud):
    """Un client HTTP de test avec des repositories vides et un faux fraud-service."""
    accounts = InMemoryAccountRepository()
    transfers = InMemoryTransferRepository()
    app.dependency_overrides[get_account_repository] = lambda: accounts
    app.dependency_overrides[get_transfer_repository] = lambda: transfers
    app.dependency_overrides[get_fraud_client] = lambda: fraud
    app.dependency_overrides[get_event_client] = FakeEventClient
    yield TestClient(app)
    app.dependency_overrides.clear()
