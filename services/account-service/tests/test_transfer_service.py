"""Tests unitaires de TransferService : une règle par test, sans HTTP."""

from decimal import Decimal
from uuid import uuid4

import pytest

from app.client.fraud_client import FraudDecision
from app.entity.transfer import TransferStatus
from app.exceptions import (
    AccountNotFoundError,
    FraudServiceUnavailableError,
    InsufficientFundsError,
    InvalidAmountError,
    SameAccountTransferError,
)
from app.repository.account_repository import InMemoryAccountRepository
from app.repository.transfer_repository import InMemoryTransferRepository
from app.service.account_service import AccountService
from app.service.transfer_service import TransferService
from tests.fakes import FakeEventClient, FakeFraudClient


@pytest.fixture
def setup():
    accounts = InMemoryAccountRepository()
    account_service = AccountService(accounts)
    alice = account_service.open_account("Alice", Decimal("100.00"))
    bob = account_service.open_account("Bob", Decimal("20.00"))
    fraud = FakeFraudClient()
    service = TransferService(accounts, InMemoryTransferRepository(), fraud, FakeEventClient())
    return service, alice, bob, fraud


def test_valid_transfer_moves_money(setup):
    service, alice, bob, _ = setup
    transfer = service.transfer(alice.id, bob.id, Decimal("30.50"))
    assert transfer.status == TransferStatus.ACCEPTED
    assert alice.balance == Decimal("69.50")
    assert bob.balance == Decimal("50.50")


def test_rule1_unknown_account(setup):
    service, alice, _, _ = setup
    with pytest.raises(AccountNotFoundError):
        service.transfer(alice.id, uuid4(), Decimal("10"))


@pytest.mark.parametrize("amount", ["0", "-5", "1.234"])
def test_rule2_invalid_amount(setup, amount):
    service, alice, bob, _ = setup
    with pytest.raises(InvalidAmountError):
        service.transfer(alice.id, bob.id, Decimal(amount))


def test_rule3_same_account(setup):
    service, alice, _, _ = setup
    with pytest.raises(SameAccountTransferError):
        service.transfer(alice.id, alice.id, Decimal("10"))


def test_rule4_insufficient_funds_moves_nothing(setup):
    service, alice, bob, _ = setup
    with pytest.raises(InsufficientFundsError):
        service.transfer(bob.id, alice.id, Decimal("20.01"))
    assert bob.balance == Decimal("20.00")
    assert alice.balance == Decimal("100.00")


def test_exact_balance_is_allowed(setup):
    service, alice, bob, _ = setup
    service.transfer(bob.id, alice.id, Decimal("20.00"))
    assert bob.balance == Decimal("0.00")


def test_history_contains_sent_and_received(setup):
    service, alice, bob, _ = setup
    service.transfer(alice.id, bob.id, Decimal("10"))
    service.transfer(bob.id, alice.id, Decimal("5"))
    assert len(service.history(alice.id)) == 2
    assert len(service.history(bob.id)) == 2


def test_history_unknown_account(setup):
    service, _, _, _ = setup
    with pytest.raises(AccountNotFoundError):
        service.history(uuid4())


# --- Règles 5 et 6 : décision de fraud-service ---


def test_rule5_review_keeps_money_and_status_pending(setup):
    service, alice, bob, fraud = setup
    fraud.decision, fraud.score_value = FraudDecision.REVIEW, 50
    transfer = service.transfer(alice.id, bob.id, Decimal("10"))
    assert transfer.status == TransferStatus.PENDING_REVIEW
    assert transfer.fraud_score == 50
    assert alice.balance == Decimal("100.00")
    assert bob.balance == Decimal("20.00")


def test_rule5_block_keeps_money_and_status_rejected(setup):
    service, alice, bob, fraud = setup
    fraud.decision, fraud.score_value = FraudDecision.BLOCK, 90
    transfer = service.transfer(alice.id, bob.id, Decimal("10"))
    assert transfer.status == TransferStatus.REJECTED
    assert alice.balance == Decimal("100.00")


def test_rule6_fraud_unavailable_moves_nothing(setup):
    service, alice, bob, fraud = setup
    fraud.available = False
    with pytest.raises(FraudServiceUnavailableError):
        service.transfer(alice.id, bob.id, Decimal("10"))
    assert alice.balance == Decimal("100.00")
    assert service.history(alice.id) == []


def test_fraud_receives_context(setup):
    service, alice, bob, fraud = setup
    service.transfer(alice.id, bob.id, Decimal("10"))
    service.transfer(alice.id, bob.id, Decimal("5"))
    first, second = fraud.calls
    assert first["known_beneficiary"] is False and first["recent_transfers"] == 0
    assert second["known_beneficiary"] is True and second["recent_transfers"] == 1
    assert second["balance"] == Decimal("90.00")


def test_rules_1_to_4_checked_before_calling_fraud(setup):
    service, alice, bob, fraud = setup
    with pytest.raises(InsufficientFundsError):
        service.transfer(bob.id, alice.id, Decimal("999"))
    assert fraud.calls == []


def test_event_carries_the_real_status():
    accounts = InMemoryAccountRepository()
    alice = AccountService(accounts).open_account("Alice", Decimal("100"))
    bob = AccountService(accounts).open_account("Bob", Decimal("0"))
    events = FakeEventClient()
    service = TransferService(
        accounts, InMemoryTransferRepository(), FakeFraudClient(FraudDecision.BLOCK, 90), events
    )
    service.transfer(alice.id, bob.id, Decimal("10"))
    assert [t.status for t in events.sent] == [TransferStatus.REJECTED]
