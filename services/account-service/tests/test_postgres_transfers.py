"""Tests sur un vrai PostgreSQL. Ignorés si TEST_DATABASE_URL n'est pas définie."""

import os
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime, timedelta
from decimal import Decimal

import psycopg
import pytest

from app.entity.account import Account
from app.entity.transfer import Transfer, TransferStatus
from app.exceptions import InsufficientFundsError
from app.repository.postgres_account_repository import PostgresAccountRepository
from app.repository.postgres_transfer_repository import PostgresTransferRepository

DSN = os.getenv("TEST_DATABASE_URL", "")
pytestmark = pytest.mark.skipif(not DSN, reason="TEST_DATABASE_URL non définie")


@pytest.fixture
def db():
    accounts, transfers = PostgresAccountRepository(DSN), PostgresTransferRepository(DSN)
    alice = accounts.save(Account(owner="Alice", balance=Decimal("100.00")))
    bob = accounts.save(Account(owner="Bob", balance=Decimal("0.00")))
    return accounts, transfers, alice, bob


def make(source, target, amount, status=TransferStatus.ACCEPTED):
    return Transfer(source.id, target.id, Decimal(amount), status, fraud_score=20)


def test_execute_moves_money_and_survives_restart(db):
    accounts, transfers, alice, bob = db
    done = transfers.execute(make(alice, bob, "40.00"), alice, bob)
    assert accounts.get(alice.id).balance == Decimal("60.00")
    assert accounts.get(bob.id).balance == Decimal("40.00")
    # Un nouveau repository = un pod redémarré : l'historique est toujours là
    assert PostgresTransferRepository(DSN).list_for_account(bob.id) == [done]


def test_failure_rolls_back_everything(db):
    accounts, transfers, alice, bob = db
    done = transfers.execute(make(alice, bob, "10.00"), alice, bob)
    # Même id : l'INSERT échoue APRÈS le débit et le crédit, qui doivent être annulés
    with pytest.raises(psycopg.errors.UniqueViolation):
        transfers.execute(done, alice, bob)
    assert accounts.get(alice.id).balance == Decimal("90.00")
    assert accounts.get(bob.id).balance == Decimal("10.00")


def test_concurrent_transfers_never_overdraw(db):
    accounts, transfers, alice, bob = db

    def attempt(_):
        try:
            transfers.execute(make(alice, bob, "30.00"), alice, bob)
            return True
        except InsufficientFundsError:
            return False

    with ThreadPoolExecutor(10) as pool:
        accepted = sum(pool.map(attempt, range(10)))
    assert accepted == 3  # 3 x 30 = 90 ; le 4e dépasserait 100
    assert accounts.get(alice.id).balance == Decimal("10.00")
    assert accounts.get(bob.id).balance == Decimal("90.00")


def test_fraud_context_queries(db):
    _, transfers, alice, bob = db
    since = datetime.now(UTC) - timedelta(minutes=10)
    transfers.save(make(alice, bob, "5.00", TransferStatus.REJECTED))
    assert transfers.count_sent_since(alice.id, since) == 1
    assert transfers.has_accepted_transfer(alice.id, bob.id) is False
    transfers.execute(make(alice, bob, "5.00"), alice, bob)
    assert transfers.count_sent_since(alice.id, since) == 2
    assert transfers.has_accepted_transfer(alice.id, bob.id) is True
