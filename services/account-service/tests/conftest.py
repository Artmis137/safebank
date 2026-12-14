import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.repository.account_repository import InMemoryAccountRepository
from app.repository.transfer_repository import InMemoryTransferRepository
from app.web.dependencies import get_account_repository, get_transfer_repository


@pytest.fixture
def client():
    """Un client HTTP de test avec des repositories vides, neufs pour chaque test."""
    accounts = InMemoryAccountRepository()
    transfers = InMemoryTransferRepository()
    app.dependency_overrides[get_account_repository] = lambda: accounts
    app.dependency_overrides[get_transfer_repository] = lambda: transfers
    yield TestClient(app)
    app.dependency_overrides.clear()
