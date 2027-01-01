"""Tests unitaires des règles anti-fraude v1, sans HTTP."""

from decimal import Decimal

import pytest

from app.dto.score import Decision, ScoreRequest
from app.service.score_service import ScoreService


def score(amount="100", balance="10000", recent=0, known=True):
    request = ScoreRequest(
        amount=Decimal(amount),
        balance=Decimal(balance),
        recent_transfers=recent,
        known_beneficiary=known,
    )
    return ScoreService().score(request)


@pytest.mark.parametrize(
    ("params", "expected"),
    [
        ({}, 0),
        ({"amount": "1000.01"}, 40),
        ({"amount": "81", "balance": "100"}, 20),
        ({"recent": 4}, 30),
        ({"known": False}, 20),
    ],
)
def test_each_rule_alone(params, expected):
    result = score(**params)
    assert result.score == expected
    assert len(result.reasons) == (1 if expected else 0)


@pytest.mark.parametrize(
    "params",
    [{"amount": "1000"}, {"amount": "80", "balance": "100"}, {"recent": 3}],
)
def test_exact_limit_does_not_trigger(params):
    assert score(**params).score == 0


@pytest.mark.parametrize(
    ("params", "expected_score", "expected_decision"),
    [
        ({"recent": 4}, 30, Decision.ALLOW),
        ({"amount": "1500"}, 40, Decision.REVIEW),
        ({"amount": "1500", "known": False}, 60, Decision.REVIEW),
        ({"amount": "1500", "recent": 4}, 70, Decision.BLOCK),
        ({"amount": "1500", "balance": "1600", "known": False}, 80, Decision.BLOCK),
    ],
)
def test_decision_thresholds(params, expected_score, expected_decision):
    result = score(**params)
    assert (result.score, result.decision) == (expected_score, expected_decision)


def test_score_is_capped_at_100():
    result = score(amount="1500", balance="1600", recent=4, known=False)
    assert result.score == 100
    assert result.decision == Decision.BLOCK
    assert len(result.reasons) == 4
