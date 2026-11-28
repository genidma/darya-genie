from fastapi import FastAPI, Depends, Header, HTTPException
from pydantic import BaseModel, Field, model_validator, field_validator
from typing import Optional
from datetime import datetime, timezone
import hashlib
import json
import math
import uuid

from . import persistence

# Documented anti-gaming cap on self-reported waste volume.
# NOT a substitute for verified measurement; just blocks absurd inflation.
MAX_ESTIMATED_VOLUME = 1_000_000.0

app = FastAPI(
    title="Darya Genie API",
    description="Central nervous system for Darya Genie platform: safety certification, field data validation, and stewardship incentives.",
    version="0.1.0"
)

# ---------------------------------------------------------------------------
# Schemas
# ---------------------------------------------------------------------------

class RestorationSchema(BaseModel):
    coordinates: list[float] = Field(..., min_length=2, max_length=2, description="[lat, lng] of planting site")
    species: str = Field(..., max_length=100)
    quantity: int = Field(..., gt=0, le=1000)
    photo_url: Optional[str] = None
    stewardship_grant: float = Field(..., gt=0, allow_inf_nan=False, description="Incentive amount in local currency")
    idempotency_key: Optional[str] = Field(None, max_length=200, description="Optional caller key to prevent double-payout replay")

    @field_validator("coordinates")
    @classmethod
    def validate_lat_lng(cls, v):
        return _validate_lat_lng(v)

    @model_validator(mode="before")
    @classmethod
    def map_bounty_to_stewardship_grant(cls, data):
        if isinstance(data, dict) and "bounty" in data:
            data["stewardship_grant"] = data.pop("bounty")
        return data

class WasteCollectionSchema(BaseModel):
    gps_coordinates: list[float] = Field(..., min_length=2, max_length=2, description="[lat, lng] of observation site")
    photo_url: str = Field(..., min_length=1, description="URL to observation photo evidence")
    waste_type: str = Field(..., min_length=1, max_length=100)
    estimated_volume: float = Field(..., gt=0, le=MAX_ESTIMATED_VOLUME, allow_inf_nan=False)

    @field_validator("gps_coordinates")
    @classmethod
    def validate_gps(cls, v):
        return _validate_lat_lng(v)

def _validate_lat_lng(v: list[float]) -> list[float]:
    if len(v) != 2:
        raise ValueError("must be [lat, lng]")
    lat, lng = v
    if not (math.isfinite(lat) and math.isfinite(lng)):
        raise ValueError("lat/lng must be finite numbers")
    if not (-90.0 <= lat <= 90.0):
        raise ValueError("latitude out of range [-90, 90]")
    if not (-180.0 <= lng <= 180.0):
        raise ValueError("longitude out of range [-180, 180]")
    return v


class PayoutResult(BaseModel):
    status: str
    tx_id: str
    amount: float
    timestamp: datetime
    duplicate: bool = False  # True if this returned an existing idempotent payout

class User(BaseModel):
    id: str
    name: str
    is_certified: bool

class CertificationPayload(BaseModel):
    """Payload sent by scripts/certification_gatekeeper.py on quiz completion."""
    wallet_id: str = Field(..., description="Mobile wallet / user identifier")
    certification_token: Optional[str] = None
    timestamp: Optional[str] = None
    status: str = Field(..., description="'CERTIFIED' or 'FAILED'")

# ---------------------------------------------------------------------------
# Persistence-backed services (SQLite via src.api.persistence)
# ---------------------------------------------------------------------------

class UserRegistry:
    """User registry backed by persistent storage (src.api.persistence)."""

    @classmethod
    async def get_user(cls, token: str) -> Optional[User]:
        row = persistence.get_user_for_auth(token)
        if row is None:
            return None
        return User(
            id=row["id"],
            name=row.get("name") or "",
            is_certified=bool(row.get("is_certified", False)),
        )

class GISService:
    """Mock GIS suitability check – in production this would query a spatial layer."""
    _suitable_sites = {(25.0, 55.0), (25.1, 55.1)}

    @classmethod
    async def is_site_ready(cls, coordinates: list[float]) -> bool:
        # Round to 1 decimal for mock
        rounded = (round(coordinates[0], 1), round(coordinates[1], 1))
        return rounded in cls._suitable_sites

class MaterialIntegrityService:
    """Anti-gaming + material-integrity checks on a waste observation.

    Honest scope: schema-level sanity + replay/dedupe against the persistent
    `observations` store. NOT yet implemented (documented, not faked):
    photo EXIF/forensic verification, image content fetching, GPS-trail /
    velocity / rate-limit checks, real waste-volume measurement, and
    third-party witness (see docs/ANTI_GAMING_AND_MATERIAL_INTEGRITY_PROTOCOL.md).
    """

    # obvious placeholder / non-evidence markers
    PLACEHOLDER_MARKERS = ("fake", "placeholder", "nophoto", "no-photo", "none")

    @classmethod
    def fingerprint(cls, data: WasteCollectionSchema) -> str:
        """Stable content hash for replay/dedupe."""
        key = json.dumps(
            {
                "photo_url": data.photo_url.strip().lower(),
                "gps": [round(data.gps_coordinates[0], 6), round(data.gps_coordinates[1], 6)],
                "waste_type": data.waste_type.strip().lower(),
                "estimated_volume": round(data.estimated_volume, 6),
            },
            sort_keys=True,
        )
        return hashlib.sha256(key.encode("utf-8")).hexdigest()

    @classmethod
    def integrity_reasons(cls, data: WasteCollectionSchema, user_id: Optional[str] = None) -> list[str]:
        """Return a list of anti-gaming violations (empty == passed)."""
        reasons: list[str] = []

        photo = data.photo_url.strip().lower()
        if any(marker in photo for marker in cls.PLACEHOLDER_MARKERS):
            reasons.append("photo_url appears to be a placeholder, not real evidence")
        if not photo.startswith(("http://", "https://")):
            reasons.append("photo_url must be an http(s) URL")

        if not data.waste_type.strip():
            reasons.append("waste_type is empty")

        vol = data.estimated_volume
        if not math.isfinite(vol) or vol <= 0:
            reasons.append("estimated_volume must be a finite number > 0")
        elif vol > MAX_ESTIMATED_VOLUME:
            reasons.append(f"estimated_volume exceeds cap {MAX_ESTIMATED_VOLUME}")

        # GPS already range/length-validated by schema; defend anyway.
        lat, lng = data.gps_coordinates[0], data.gps_coordinates[1]
        if not (math.isfinite(lat) and math.isfinite(lng)):
            reasons.append("gps_coordinates must be finite")
        elif not (-90.0 <= lat <= 90.0 and -180.0 <= lng <= 180.0):
            reasons.append("gps_coordinates out of range")

        # replay / duplicate detection against persistent store
        if persistence.observation_exists(cls.fingerprint(data)):
            reasons.append("duplicate observation (replay)")

        return reasons

    @classmethod
    async def validate_observation(cls, data: WasteCollectionSchema, user_id: Optional[str] = None) -> bool:
        """Backwards-compatible boolean form."""
        return not cls.integrity_reasons(data, user_id)

class PayoutGateway:
    """Mock payout gateway – in production this would call a real payment provider.

    Honest: provider is NOT real; no signature/amount verification, no real
    settlement. What IS real here is payout IDEMPOTENCY on our persistent
    store: if `idempotency_key` is given and a payout already exists for it,
    the existing payout is returned and no second payout/ledger is created.
    Real payout verification (provider signature, amount, reconciliation,
    webhook auth) is a separate, unimplemented step; my payout-claim is not
    a substitute for it, and claim-before-payout needs compensating handling
    if a real provider call can fail after we record.
    """
    @classmethod
    async def process_payout(
        cls, user_id: str, amount: float, idempotency_key: Optional[str] = None
    ) -> PayoutResult:
        if idempotency_key:
            existing = persistence.get_payout(idempotency_key)
            if existing is not None:
                return PayoutResult(
                    status=existing.get("status", "success"),
                    tx_id=existing["tx_id"],
                    amount=existing["amount"],
                    timestamp=datetime.fromisoformat(existing["timestamp"]),
                    duplicate=True,
                )
        payout = PayoutResult(
            status="success",
            tx_id=str(uuid.uuid4()),
            amount=amount,
            timestamp=datetime.now(timezone.utc),
        )
        if idempotency_key:
            # atomic claim; if a concurrent call already recorded it, return theirs
            if not persistence.record_payout(
                user_id=user_id,
                idempotency_key=idempotency_key,
                amount=amount,
                tx_id=payout.tx_id,
                status=payout.status,
                timestamp=payout.timestamp.isoformat(),
            ):
                existing = persistence.get_payout(idempotency_key)
                if existing is not None:
                    return PayoutResult(
                        status=existing.get("status", "success"),
                        tx_id=existing["tx_id"],
                        amount=existing["amount"],
                        timestamp=datetime.fromisoformat(existing["timestamp"]),
                    )
        return payout

class GlobalLedger:
    """Append-only ledger backed by persistent storage (src.api.persistence)."""

    @classmethod
    async def commit(cls, user_id: str, action: str, tx_id: str) -> None:
        persistence.append_ledger(user_id, action, tx_id)

    @classmethod
    def entries(cls, user_id: Optional[str] = None) -> list:
        return persistence.list_ledger(user_id)

# ---------------------------------------------------------------------------
# Middleware / Dependency
# ---------------------------------------------------------------------------

async def get_current_user(token: str = Header(...)) -> User:
    user = await UserRegistry.get_user(token)
    if user is None:
        raise HTTPException(status_code=401, detail="Invalid or missing token")
    if not user.is_certified:
        raise HTTPException(status_code=403, detail="Certification Required")
    return user

# ---------------------------------------------------------------------------
# Endpoints
# ---------------------------------------------------------------------------

@app.get("/health")
async def health_check():
    return {"status": "ok", "service": "darya-genie-api"}

@app.post("/api/certify")
async def certify(data: CertificationPayload):
    """
    Record certification outcome.

    Called by scripts/certification_gatekeeper.py upon quiz completion.
    On status == "CERTIFIED", persistently marks the wallet's user certified.
    """
    if data.status.upper() != "CERTIFIED":
        return {
            "status": "ok",
            "certified": False,
            "wallet_id": data.wallet_id,
            "reason": data.status,
        }
    user = persistence.certify_wallet(
        wallet_id=data.wallet_id,
        certification_token=data.certification_token,
        certified_at=data.timestamp,
    )
    return {
        "status": "ok",
        "certified": bool(user.get("is_certified", False)),
        "wallet_id": data.wallet_id,
        "user_id": user.get("id"),
    }

@app.post("/api/v1/submit_restoration", response_model=PayoutResult)
async def submit_planting(data: RestorationSchema, user: User = Depends(get_current_user)):
    """
    Submit a mangrove restoration planting record.

    Steps:
    1. Validate that the planting site is suitable according to the GIS layer.
    2. Process the stewardship incentive payout.
    3. Commit the transaction to the global ledger.
    """
    if not await GISService.is_site_ready(data.coordinates):
        raise HTTPException(status_code=400, detail="Invalid Planting Site")

    payment = await PayoutGateway.process_payout(
        user.id, amount=data.stewardship_grant, idempotency_key=data.idempotency_key
    )
    if not payment.duplicate:
        await GlobalLedger.commit(user.id, "restoration", payment.tx_id)

    return payment

async def _process_observation(data: WasteCollectionSchema, user: User) -> PayoutResult:
    """Anti-gaming checks -> atomic replay claim -> payout -> ledger."""
    reasons = MaterialIntegrityService.integrity_reasons(data, user.id)
    if reasons:
        raise HTTPException(
            status_code=400,
            detail="anti-gaming detected: observation integrity check failed: " + "; ".join(reasons),
        )

    fingerprint = MaterialIntegrityService.fingerprint(data)
    incentive = data.estimated_volume * 0.5
    if not math.isfinite(incentive):  # defence in depth
        raise HTTPException(status_code=400, detail="anti-gaming detected: non-finite incentive")

    # Atomically claim the fingerprint BEFORE paying out (single-writer SQLite).
    if not persistence.record_observation(
        user_id=user.id,
        fingerprint=fingerprint,
        photo_url=data.photo_url,
        gps_coordinates=data.gps_coordinates,
        waste_type=data.waste_type,
        estimated_volume=data.estimated_volume,
    ):
        raise HTTPException(status_code=400, detail="anti-gaming detected: duplicate observation (replay)")

    payment = await PayoutGateway.process_payout(user.id, amount=incentive, idempotency_key=fingerprint)
    persistence.set_observation_tx(fingerprint, payment.tx_id)
    if not payment.duplicate:
        await GlobalLedger.commit(user.id, "material_observation", payment.tx_id)

    return payment


@app.post("/api/v1/submit_material_observation", response_model=PayoutResult)
async def submit_observation(data: WasteCollectionSchema, user: User = Depends(get_current_user)):
    """
    Submit a material observation record.

    Steps:
    1. Run integrity checks on the submission.
    2. Process the stewardship incentive payout.
    3. Commit the transaction to the global ledger.
    """
    return await _process_observation(data, user)

@app.post("/api/v1/submit_waste_collection", response_model=PayoutResult)
async def submit_waste_collection(data: WasteCollectionSchema, user: User = Depends(get_current_user)):
    """
    Submit a waste collection observation record.

    Steps:
    1. Run integrity checks on the submission.
    2. Process the stewardship incentive payout.
    3. Commit the transaction to the global ledger.
    """
    return await _process_observation(data, user)
