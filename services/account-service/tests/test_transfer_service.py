"""Tests unitaires de TransferService : une règle par test, sans HTTP."""

from decimal import Decimal
from uuid import uuid4

import pytest

from app.entity.transfer import TransferStatus
from app.exceptions import (
    AccountNotFoundError,
    InsufficientFundsError,
    InvalidAmountError,
    SameAccountTransferError,
)
from app.repository.account_repository import InMemoryAccountRepository
from app.repository.transfer_repository import InMemoryTransferRepository
from app.service.account_service import AccountService
from app.service.transfer_service import TransferService


@pytest.fixture
def setup():
    accounts = InMemoryAccountRepository()
    account_service = AccountService(accounts)
    alice = account_service.open_account("Alice", Decimal("100.00"))
    bob = account_service.open_account("Bob", Decimal("20.00"))
    return TransferService(accounts, InMemoryTransferRepository()), alice, bob


def test_valid_transfer_moves_money(setup):
    service, alice, bob = setup
    transfer = service.transfer(alice.id, bob.id, Decimal("30.50"))
    assert transfer.status == TransferStatus.ACCEPTED
    assert alice.balance == Decimal("69.50")
    assert bob.balance == Decimal("50.50")


def test_rule1_unknown_account(setup):
    service, alice, _ = setup
    with pytest.raises(AccountNotFoundError):
        service.transfer(alice.id, uuid4(), Decimal("10"))


@pytest.mark.parametrize("amount", ["0", "-5", "1.234"])
def test_rule2_invalid_amount(setup, amount):
    service, alice, bob = setup
    with pytest.raises(InvalidAmountError):
        service.transfer(alice.id, bob.id, Decimal(amount))


def test_rule3_same_account(setup):
    service, alice, _ = setup
    with pytest.raises(SameAccountTransferError):
        service.transfer(alice.id, alice.id, Decimal("10"))


def test_rule4_insufficient_funds_moves_nothing(setup):
    service, alice, bob = setup
    with pytest.raises(InsufficientFundsError):
        service.transfer(bob.id, alice.id, Decimal("20.01"))
    assert bob.balance == Decimal("20.00")
    assert alice.balance == Decimal("100.00")


def test_exact_balance_is_allowed(setup):
    service, alice, bob = setup
    service.transfer(bob.id, alice.id, Decimal("20.00"))
    assert bob.balance == Decimal("0.00")


def test_history_contains_sent_and_received(setup):
    service, alice, bob = setup
    service.transfer(alice.id, bob.id, Decimal("10"))
    service.transfer(bob.id, alice.id, Decimal("5"))
    assert len(service.history(alice.id)) == 2
    assert len(service.history(bob.id)) == 2


def test_history_unknown_account(setup):
    service, _, _ = setup
    with pytest.raises(AccountNotFoundError):
        service.history(uuid4())
