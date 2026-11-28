"""Payout idempotency + no duplicate ledger + webhook verification seam."""
import pytest
from httpx import AsyncClient, ASGITransport

from src.api import persistence
from src.api.main import app, GlobalLedger


@pytest.fixture
def client():
    transport = ASGITransport(app=app)
    return AsyncClient(transport=transport, base_url="http://test")


@pytest.mark.asyncio
async def test_restoration_idempotency_key_no_double_payout(client):
    headers = {"token": "token-abc-123"}
    payload = {
        "coordinates": [25.0, 55.0],
        "species": "Rhizophora mucronata",
        "quantity": 5,
        "bounty": 3.0,
        "idempotency_key": "restoration-xyz-1",
    }
    r1 = await client.post("/api/v1/submit_restoration", json=payload, headers=headers)
    assert r1.status_code == 200, r1.text
    tx1 = r1.json()["tx_id"]
    assert r1.json()["duplicate"] is False

    r2 = await client.post("/api/v1/submit_restoration", json=payload, headers=headers)
    assert r2.status_code == 200
    assert r2.json()["tx_id"] == tx1                 # same payout, not a new one
    assert r2.json()["duplicate"] is True

    ledger = GlobalLedger.entries()
    assert len(ledger) == 1                          # no duplicate ledger
    assert len(persistence.list_ledger()) == 1
    assert len([e for e in ledger if e["action"] == "restoration"]) == 1


@pytest.mark.asyncio
async def test_waste_replay_no_double_payout_no_dup_ledger(client):
    headers = {"token": "token-abc-123"}
    obs = {
        "gps_coordinates": [25.2, 55.3],
        "photo_url": "https://example.com/p.jpg",
        "waste_type": "plastic",
        "estimated_volume": 8.0,
    }
    r1 = await client.post("/api/v1/submit_waste_collection", json=obs, headers=headers)
    assert r1.status_code == 200
    r2 = await client.post("/api/v1/submit_waste_collection", json=obs, headers=headers)
    assert r2.status_code == 400  # anti-gaming replay
    assert len(GlobalLedger.entries()) == 1

def test_payment_gateway_verify_transaction_default_deny():
    # payment_gateway requires rclpy (ROS2); import its function in isolation.
    import importlib.util, pathlib
    path = pathlib.Path("src/payment_gateway/app.py")
    src_text = path.read_text()
    # verify_transaction itself is dependency-free; exec just that def.
    ns: dict = {}
    start = src_text.index("def verify_transaction")
    end = src_text.index("@app.post", start)
    exec(src_text[start:end], ns)
    assert ns["verify_transaction"]({"amount": 100}) is False
