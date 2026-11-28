"""Tests for SQLite-backed persistence and the certification endpoint."""
import pytest
from httpx import AsyncClient, ASGITransport

from src.api import persistence
from src.api.main import app, GlobalLedger


@pytest.fixture
def client():
    transport = ASGITransport(app=app)
    return AsyncClient(transport=transport, base_url="http://test")


@pytest.mark.asyncio
async def test_certify_endpoint_persists_certification(client):
    """Payload shape matches scripts/certification_gatekeeper.py."""
    payload = {
        "wallet_id": "03001234567",
        "certification_token": "abc123def4567890",
        "timestamp": "2026-11-28T00:00:00+00:00",
        "status": "CERTIFIED",
    }
    resp = await client.post("/api/certify", json=payload)
    assert resp.status_code == 200
    assert resp.json()["certified"] is True

    # Persisted: a separate query sees the certified user.
    user = persistence.get_user_by_wallet("03001234567")
    assert user is not None
    assert user["is_certified"] is True
    assert user["certification_token"] == "abc123def4567890"

    # Certified wallet can authenticate for payouts.
    pay = await client.post(
        "/api/v1/submit_waste_collection",
        json={
            "gps_coordinates": [25.2, 55.3],
            "photo_url": "https://example.com/p.jpg",
            "waste_type": "plastic",
            "estimated_volume": 4.0,
        },
        headers={"token": "03001234567"},
    )
    assert pay.status_code == 200
    assert pay.json()["amount"] == 2.0


@pytest.mark.asyncio
async def test_certify_failed_does_not_certify(client):
    resp = await client.post(
        "/api/certify",
        json={"wallet_id": "9999", "status": "FAILED"},
    )
    assert resp.status_code == 200
    assert resp.json()["certified"] is False
    assert persistence.get_user_by_wallet("9999") is None


@pytest.mark.asyncio
async def test_ledger_is_persisted(client):
    """A payout appends a durable ledger entry."""
    resp = await client.post(
        "/api/v1/submit_waste_collection",
        json={
            "gps_coordinates": [25.2, 55.3],
            "photo_url": "https://example.com/p.jpg",
            "waste_type": "plastic",
            "estimated_volume": 10.0,
        },
        headers={"token": "token-abc-123"},
    )
    assert resp.status_code == 200
    tx_id = resp.json()["tx_id"]

    entries = GlobalLedger.entries()
    assert len(entries) == 1
    assert entries[0]["tx_id"] == tx_id
    assert entries[0]["action"] == "material_observation"
    assert entries[0]["user_id"] == "u1"

    # Survives a fresh read (not just in-memory).
    assert persistence.list_ledger()[0]["tx_id"] == tx_id


def test_certification_survives_new_connection(tmp_path):
    """Data persists across separate connections (i.e. real file storage)."""
    db = str(tmp_path / "persist.sqlite3")
    persistence.init_db(db)
    persistence.certify_wallet("w1", certification_token="t", path=db)
    # Re-open fresh; nothing is held in process memory.
    again = persistence.get_user_by_wallet("w1", path=db)
    assert again is not None and again["is_certified"] is True


# ---------------------------------------------------------------------------
# Anti-gaming / material-integrity
# ---------------------------------------------------------------------------
import math

import pytest
from pydantic import ValidationError

from src.api.main import WasteCollectionSchema, MaterialIntegrityService, MAX_ESTIMATED_VOLUME


VALID_OBS = {
    "gps_coordinates": [25.2, 55.3],
    "photo_url": "https://example.com/photo.jpg",
    "waste_type": "plastic",
    "estimated_volume": 10.0,
}


def test_schema_rejects_nonfinite_volume():
    for bad in (float("inf"), float("nan"), -float("inf")):
        with pytest.raises(ValidationError):
            WasteCollectionSchema(**{**VALID_OBS, "estimated_volume": bad})


def test_schema_rejects_bad_gps():
    # wrong length
    with pytest.raises(ValidationError):
        WasteCollectionSchema(**{**VALID_OBS, "gps_coordinates": [25.2]})
    with pytest.raises(ValidationError):
        WasteCollectionSchema(**{**VALID_OBS, "gps_coordinates": [25.2, 55.3, 9.0]})
    # out of range
    with pytest.raises(ValidationError):
        WasteCollectionSchema(**{**VALID_OBS, "gps_coordinates": [91.0, 55.3]})
    with pytest.raises(ValidationError):
        WasteCollectionSchema(**{**VALID_OBS, "gps_coordinates": [25.2, 181.0]})
    # non-finite
    with pytest.raises(ValidationError):
        WasteCollectionSchema(**{**VALID_OBS, "gps_coordinates": [float("nan"), 55.3]})


def test_schema_rejects_absurd_volume_cap():
    with pytest.raises(ValidationError):
        WasteCollectionSchema(**{**VALID_OBS, "estimated_volume": MAX_ESTIMATED_VOLUME + 1})


@pytest.mark.asyncio
async def test_anti_gaming_replay_duplicate(client):
    """Identical observation twice -> second is rejected as replay."""
    headers = {"token": "token-abc-123"}
    r1 = await client.post("/api/v1/submit_waste_collection", json=VALID_OBS, headers=headers)
    assert r1.status_code == 200, r1.text
    r2 = await client.post("/api/v1/submit_waste_collection", json=VALID_OBS, headers=headers)
    assert r2.status_code == 400
    assert "anti-gaming" in r2.json()["detail"].lower()


@pytest.mark.asyncio
async def test_anti_gaming_placeholder_and_non_http_photo(client):
    headers = {"token": "token-abc-123"}
    # placeholder marker
    r = await client.post(
        "/api/v1/submit_waste_collection",
        json={**VALID_OBS, "photo_url": "https://example.com/placeholder.jpg"},
        headers=headers,
    )
    assert r.status_code == 400 and "anti-gaming" in r.json()["detail"].lower()
    # non-http
    r = await client.post(
        "/api/v1/submit_waste_collection",
        json={**VALID_OBS, "photo_url": "file:///etc/passwd", "gps_coordinates": [25.21, 55.31]},
        headers=headers,
    )
    assert r.status_code == 400 and "anti-gaming" in r.json()["detail"].lower()
