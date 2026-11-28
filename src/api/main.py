from fastapi import FastAPI, Depends, Header, HTTPException
from pydantic import BaseModel, Field, model_validator
from typing import Optional
from datetime import datetime, timezone
import uuid

from . import persistence

app = FastAPI(
    title="Darya Genie API",
    description="Central nervous system for Darya Genie platform: safety certification, field data validation, and stewardship incentives.",
    version="0.1.0"
)

# ---------------------------------------------------------------------------
# Schemas
# ---------------------------------------------------------------------------

class RestorationSchema(BaseModel):
    coordinates: list[float] = Field(..., description="[lat, lng] of planting site")
    species: str = Field(..., max_length=100)
    quantity: int = Field(..., gt=0, le=1000)
    photo_url: Optional[str] = None
    stewardship_grant: float = Field(..., gt=0, description="Incentive amount in local currency")

    @model_validator(mode="before")
    @classmethod
    def map_bounty_to_stewardship_grant(cls, data):
        if isinstance(data, dict) and "bounty" in data:
            data["stewardship_grant"] = data.pop("bounty")
        return data

class WasteCollectionSchema(BaseModel):
    gps_coordinates: list[float] = Field(..., description="[lat, lng] of observation site")
    photo_url: str
    waste_type: str
    estimated_volume: float = Field(..., gt=0)

class PayoutResult(BaseModel):
    status: str
    tx_id: str
    amount: float
    timestamp: datetime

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
    """Mock integrity checks – in production this would validate photo metadata, GPS trails, etc."""
    @classmethod
    async def validate_observation(cls, data: WasteCollectionSchema) -> bool:
        # Simple mock: reject if photo_url is suspicious
        if "fake" in data.photo_url.lower():
            return False
        return True

class PayoutGateway:
    """Mock payout gateway – in production this would call a real payment provider."""
    @classmethod
    async def process_payout(cls, user_id: str, amount: float) -> PayoutResult:
        return PayoutResult(
            status="success",
            tx_id=str(uuid.uuid4()),
            amount=amount,
            timestamp=datetime.now(timezone.utc)
        )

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

    payment = await PayoutGateway.process_payout(user.id, amount=data.stewardship_grant)
    await GlobalLedger.commit(user.id, "restoration", payment.tx_id)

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
    if not await MaterialIntegrityService.validate_observation(data):
        raise HTTPException(status_code=400, detail="anti-gaming detected: observation integrity check failed")

    # Example incentive calculation: fixed rate per volume
    incentive = data.estimated_volume * 0.5
    payment = await PayoutGateway.process_payout(user.id, amount=incentive)
    await GlobalLedger.commit(user.id, "material_observation", payment.tx_id)

    return payment

@app.post("/api/v1/submit_waste_collection", response_model=PayoutResult)
async def submit_waste_collection(data: WasteCollectionSchema, user: User = Depends(get_current_user)):
    """
    Submit a waste collection observation record.

    Steps:
    1. Run integrity checks on the submission.
    2. Process the stewardship incentive payout.
    3. Commit the transaction to the global ledger.
    """
    if not await MaterialIntegrityService.validate_observation(data):
        raise HTTPException(status_code=400, detail="anti-gaming detected: observation integrity check failed")

    # Example incentive calculation: fixed rate per volume
    incentive = data.estimated_volume * 0.5
    payment = await PayoutGateway.process_payout(user.id, amount=incentive)
    await GlobalLedger.commit(user.id, "material_observation", payment.tx_id)

    return payment
