from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)

VALID = {"amount": "150.00", "balance": "1000.00", "recent_transfers": 0, "known_beneficiary": True}


def test_health():
    assert client.get("/health").json() == {"status": "ok"}


def test_score_respects_contract():
    response = client.post("/score", json=VALID)
    assert response.status_code == 200
    body = response.json()
    assert set(body) == {"score", "decision", "reasons"}
    assert 0 <= body["score"] <= 100
    assert body["decision"] in {"ALLOW", "REVIEW", "BLOCK"}


def test_invalid_request_422():
    response = client.post("/score", json={**VALID, "amount": "-1"})
    assert response.status_code == 422
