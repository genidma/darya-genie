"""
Darya Certification Authentication Middleware
Ensures only certified collectors can receive micro-incentive payouts.

User state is backed by persistent storage (src.api.persistence); the
previous in-memory mock registry has been replaced.
"""

from fastapi import HTTPException, Depends
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from typing import Optional

from . import persistence


class UserRegistry:
    """User registry backed by persistent storage (src.api.persistence)."""

    def __init__(self):
        # Persistence is initialised lazily on first use (not at import time).
        pass

    def is_certified(self, wallet_id: str) -> bool:
        """Check if user has valid certification."""
        return persistence.is_certified(wallet_id)

    def get_user(self, wallet_id: str) -> Optional[dict]:
        """Retrieve user record."""
        return persistence.get_user_by_wallet(wallet_id) or persistence.get_user_for_auth(wallet_id)

    def certify_user(self, wallet_id: str, token: str) -> bool:
        """Record successful certification."""
        persistence.certify_wallet(wallet_id, certification_token=token)
        return True


user_registry = UserRegistry()


def certify_user(wallet_id: str, token: str) -> bool:
    """
    FastAPI endpoint handler for certification POST.
    Called by certification_gatekeeper.py upon quiz completion.
    """
    return user_registry.certify_user(wallet_id, token)


def require_certification(
    credentials: HTTPAuthorizationCredentials = Depends(HTTPBearer()),
) -> bool:
    """
    Dependency that validates user certification before payment processing.
    Raises HTTPException if user is not certified.
    """
    wallet_id = credentials.credentials if credentials else None

    if not wallet_id or not user_registry.is_certified(wallet_id):
        raise HTTPException(
            status_code=403,
            detail={
                "error": "CERTIFICATION_REQUIRED",
                "message": "Complete Safety-First Certification before receiving payouts",
                "redirect": "/docs/safety/"
            }
        )
    return True


def check_certification_status(wallet_request) -> dict:
    """
    Utility function for checking certification status on webhook calls.
    Returns status dict for payment processing decisions.
    """
    wallet_id = wallet_request.get("sender_wallet")

    if not wallet_id:
        return {"certified": False, "reason": "NO_WALLET_PROVIDED"}

    if user_registry.is_certified(wallet_id):
        return {"certified": True, "reason": "VALID_CERTIFICATION"}

    return {
        "certified": False,
        "reason": "USER_NOT_CERTIFIED",
        "action": "HOLD_PAYOUT"
    }
