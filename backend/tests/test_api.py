import os
from pathlib import Path

os.environ["DATABASE_PATH"] = "data/test-finally.sqlite3"
os.environ["ASSISTANT_PROVIDER"] = "local"

from fastapi.testclient import TestClient

from app.database import init_db
from app.main import app


client = TestClient(app)


def setup_module() -> None:
    db_path = Path("data/test-finally.sqlite3")
    if db_path.exists():
        db_path.unlink()
    init_db()


def login_token() -> str:
    response = client.post(
        "/api/auth/login", json={"email": "demo@example.com", "password": "password"}
    )
    assert response.status_code == 200
    return response.json()["token"]


def auth_headers() -> dict[str, str]:
    return {"Authorization": f"Bearer {login_token()}"}


def test_health() -> None:
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_workstation_seeded() -> None:
    response = client.get("/api/workstation", headers=auth_headers())
    assert response.status_code == 200
    payload = response.json()
    assert len(payload["quotes"]) >= 10
    assert payload["portfolio"]["cash"] == 10000
    assert payload["settings"]["assistant_auto_trade"] is False


def test_buy_trade_updates_portfolio() -> None:
    headers = auth_headers()
    trade = client.post("/api/trades", headers=headers, json={"symbol": "AAPL", "side": "buy", "quantity": 2})
    assert trade.status_code == 200
    assert trade.json()["side"] == "buy"
    workstation = client.get("/api/workstation", headers=headers).json()
    holding = next(item for item in workstation["portfolio"]["holdings"] if item["symbol"] == "AAPL")
    assert holding["quantity"] >= 2
    assert workstation["portfolio"]["cash"] < 10000


def test_watchlist_can_add_symbol() -> None:
    headers = auth_headers()
    response = client.post("/api/watchlist", headers=headers, json={"symbol": "SPY"})
    assert response.status_code == 200
    workstation = client.get("/api/workstation", headers=headers).json()
    assert any(quote["symbol"] == "SPY" for quote in workstation["quotes"])


def test_assistant_requires_confirmation_by_default() -> None:
    headers = auth_headers()
    response = client.post("/api/assistant", headers=headers, json={"message": "buy 1 shares of MSFT"})
    assert response.status_code == 200
    payload = response.json()
    assert payload["auto_executed"] is False
    assert payload["actions"][0]["status"] == "pending"

    action_id = payload["actions"][0]["id"]
    confirmed = client.post(f"/api/assistant/actions/{action_id}/confirm", headers=headers)
    assert confirmed.status_code == 200
    assert confirmed.json()["status"] == "applied"


def test_assistant_can_add_watchlist_symbol() -> None:
    headers = auth_headers()
    response = client.post("/api/assistant", headers=headers, json={"message": "add V to the watchlist"})
    assert response.status_code == 200
    payload = response.json()
    assert payload["actions"][0]["action_type"] == "watchlist_add"
    action_id = payload["actions"][0]["id"]
    confirmed = client.post(f"/api/assistant/actions/{action_id}/confirm", headers=headers)
    assert confirmed.status_code == 200
    workstation = client.get("/api/workstation", headers=headers).json()
    assert any(quote["symbol"] == "V" for quote in workstation["quotes"])


def test_assistant_can_suggest_rebalance_action() -> None:
    headers = auth_headers()
    response = client.post("/api/assistant", headers=headers, json={"message": "please suggest a rebalance"})
    assert response.status_code == 200
    payload = response.json()
    assert "rebalance" in payload["reply"].lower() or "cash" in payload["reply"].lower()
    assert all(action["action_type"] == "trade" for action in payload["actions"])


def test_auto_trade_setting_executes_assistant_trade() -> None:
    headers = auth_headers()
    settings = client.patch("/api/settings", headers=headers, json={"assistant_auto_trade": True})
    assert settings.status_code == 200
    response = client.post("/api/assistant", headers=headers, json={"message": "buy 1 shares of JPM"})
    assert response.status_code == 200
    payload = response.json()
    assert payload["auto_executed"] is True
    assert payload["actions"] == []
