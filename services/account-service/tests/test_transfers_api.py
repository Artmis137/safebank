"""Tests API de /transfers : on vérifie les codes HTTP renvoyés au client."""

from uuid import uuid4

from app.client.fraud_client import FraudDecision


def open_account(client, owner, balance):
    return client.post("/accounts", json={"owner": owner, "initial_balance": balance}).json()


def test_transfer_201_and_balances_updated(client):
    alice = open_account(client, "Alice", "100.00")
    bob = open_account(client, "Bob", "0")
    response = client.post(
        "/transfers",
        json={"from_account_id": alice["id"], "to_account_id": bob["id"], "amount": "40.00"},
    )
    assert response.status_code == 201
    assert response.json()["status"] == "ACCEPTED"
    assert client.get(f"/accounts/{alice['id']}").json()["balance"] == "60.00"
    assert client.get(f"/accounts/{bob['id']}").json()["balance"] == "40.00"


def test_unknown_account_404(client):
    alice = open_account(client, "Alice", "100")
    response = client.post(
        "/transfers",
        json={"from_account_id": alice["id"], "to_account_id": str(uuid4()), "amount": "10"},
    )
    assert response.status_code == 404


def test_three_decimals_422(client):
    alice = open_account(client, "Alice", "100")
    bob = open_account(client, "Bob", "0")
    response = client.post(
        "/transfers",
        json={"from_account_id": alice["id"], "to_account_id": bob["id"], "amount": "1.234"},
    )
    assert response.status_code == 422


def test_negative_amount_422(client):
    alice = open_account(client, "Alice", "100")
    bob = open_account(client, "Bob", "0")
    response = client.post(
        "/transfers",
        json={"from_account_id": alice["id"], "to_account_id": bob["id"], "amount": "-10"},
    )
    assert response.status_code == 422


def test_same_account_422(client):
    alice = open_account(client, "Alice", "100")
    response = client.post(
        "/transfers",
        json={"from_account_id": alice["id"], "to_account_id": alice["id"], "amount": "10"},
    )
    assert response.status_code == 422


def test_insufficient_funds_422(client):
    alice = open_account(client, "Alice", "10")
    bob = open_account(client, "Bob", "0")
    response = client.post(
        "/transfers",
        json={"from_account_id": alice["id"], "to_account_id": bob["id"], "amount": "50"},
    )
    assert response.status_code == 422
    assert "Solde insuffisant" in response.json()["detail"]


def test_history(client):
    alice = open_account(client, "Alice", "100")
    bob = open_account(client, "Bob", "0")
    client.post(
        "/transfers",
        json={"from_account_id": alice["id"], "to_account_id": bob["id"], "amount": "10"},
    )
    history = client.get(f"/accounts/{bob['id']}/transfers")
    assert history.status_code == 200
    assert len(history.json()) == 1


def test_history_unknown_account_404(client):
    assert client.get(f"/accounts/{uuid4()}/transfers").status_code == 404


def test_block_returns_201_rejected_and_keeps_balance(client, fraud):
    fraud.decision = FraudDecision.BLOCK
    alice = open_account(client, "Alice", "100")
    bob = open_account(client, "Bob", "0")
    response = client.post(
        "/transfers",
        json={"from_account_id": alice["id"], "to_account_id": bob["id"], "amount": "10"},
    )
    assert response.status_code == 201
    assert response.json()["status"] == "REJECTED"
    assert client.get(f"/accounts/{alice['id']}").json()["balance"] == "100"


def test_fraud_unavailable_503(client, fraud):
    fraud.available = False
    alice = open_account(client, "Alice", "100")
    bob = open_account(client, "Bob", "0")
    response = client.post(
        "/transfers",
        json={"from_account_id": alice["id"], "to_account_id": bob["id"], "amount": "10"},
    )
    assert response.status_code == 503
    assert client.get(f"/accounts/{alice['id']}").json()["balance"] == "100"
