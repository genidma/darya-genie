"""
SQLite-backed persistence for Darya Genie.

Replaces the previous in-memory mock registries (UserRegistry / GlobalLedger)
with a real, file-backed store using only the Python standard library.

Scope notes (honest limitations):
- SQLite is a local file on ONE machine. It is NOT safe to share a single
  SQLite file across multiple machines (especially over a network filesystem),
  and it allows only one writer at a time. Running the app on multiple
  machines requires a shared server database (e.g. Postgres); that migration
  is intentionally NOT implemented in this module yet.
- Tokens are stored as plain text. This is no weaker than the current mock,
  but it is NOT production-grade auth. Real authentication/authorization is
  a separate, later piece of work.
- The database file is runtime state and is gitignored; it is never committed.

Location: environment variable DARYA_DB_PATH, default "darya.sqlite3".
Each call opens a short-lived connection; the file persists on disk.
"""

from __future__ import annotations

import os
import sqlite3
import uuid
from datetime import datetime, timezone
from typing import Any, Optional

DEFAULT_DB_PATH = "darya.sqlite3"

SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
    id                 TEXT PRIMARY KEY,
    name               TEXT NOT NULL DEFAULT '',
    token              TEXT UNIQUE,
    wallet_id          TEXT UNIQUE,
    is_certified       INTEGER NOT NULL DEFAULT 0,
    certification_token TEXT,
    certified_at       TEXT
);

CREATE TABLE IF NOT EXISTS ledger (
    id        INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id   TEXT NOT NULL,
    action    TEXT NOT NULL,
    tx_id     TEXT NOT NULL,
    timestamp TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS payouts (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id         TEXT NOT NULL,
    idempotency_key TEXT UNIQUE NOT NULL,
    amount          REAL NOT NULL,
    tx_id           TEXT NOT NULL,
    status          TEXT NOT NULL,
    timestamp       TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS observations (
    id               INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id          TEXT NOT NULL,
    fingerprint      TEXT UNIQUE NOT NULL,
    photo_url        TEXT,
    gps_lat          REAL,
    gps_lng          REAL,
    waste_type       TEXT,
    estimated_volume REAL,
    tx_id            TEXT,
    timestamp        TEXT NOT NULL
);
"""


def _utcnow() -> str:
    return datetime.now(timezone.utc).isoformat()


def db_path() -> str:
    """Current database file path (env DARYA_DB_PATH, default darya.sqlite3)."""
    return os.environ.get("DARYA_DB_PATH", DEFAULT_DB_PATH)


def _connect(path: Optional[str] = None) -> sqlite3.Connection:
    target = path if path is not None else db_path()
    parent = os.path.dirname(os.path.abspath(target))
    if parent:
        os.makedirs(parent, exist_ok=True)
    conn = sqlite3.connect(target)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    # WAL improves concurrent readers/writers on a single machine.
    try:
        conn.execute("PRAGMA journal_mode = WAL")
    except sqlite3.DatabaseError:
        pass
    return conn


def init_db(path: Optional[str] = None) -> None:
    """Create tables if they do not exist."""
    with _connect(path) as conn:
        conn.executescript(SCHEMA)


def reset_db(path: Optional[str] = None) -> None:
    """Drop all data and recreate an empty schema. Intended for tests."""
    with _connect(path) as conn:
        conn.executescript(
            """
            DROP TABLE IF EXISTS payouts;
            DROP TABLE IF EXISTS observations;
            DROP TABLE IF EXISTS ledger;
            DROP TABLE IF EXISTS users;
            """
        )
        conn.executescript(SCHEMA)


def _row_to_dict(row: Optional[sqlite3.Row]) -> Optional[dict[str, Any]]:
    if row is None:
        return None
    d = dict(row)
    d["is_certified"] = bool(d.get("is_certified", 0))
    return d


# ---------------------------------------------------------------------------
# Users
# ---------------------------------------------------------------------------

def upsert_user(
    *,
    id: Optional[str] = None,
    name: str = "",
    token: Optional[str] = None,
    wallet_id: Optional[str] = None,
    is_certified: bool = False,
    certification_token: Optional[str] = None,
    certified_at: Optional[str] = None,
    path: Optional[str] = None,
) -> dict[str, Any]:
    """Insert or update a user. Existing rows are matched by id, then token,
    then wallet_id. Fields not provided keep their current values."""
    init_db(path)
    user_id = id
    with _connect(path) as conn:
        if user_id is None:
            user_id = _find_id(conn, token=token, wallet_id=wallet_id)
        if user_id is None:
            user_id = str(uuid.uuid4())
            conn.execute(
                """
                INSERT INTO users
                    (id, name, token, wallet_id, is_certified,
                     certification_token, certified_at)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    user_id,
                    name,
                    token,
                    wallet_id,
                    int(is_certified),
                    certification_token,
                    certified_at,
                ),
            )
        else:
            conn.execute(
                """
                UPDATE users SET
                    name = COALESCE(NULLIF(?, ''), name),
                    token = COALESCE(?, token),
                    wallet_id = COALESCE(?, wallet_id),
                    is_certified = ?,
                    certification_token = COALESCE(?, certification_token),
                    certified_at = COALESCE(?, certified_at)
                WHERE id = ?
                """,
                (
                    name,
                    token,
                    wallet_id,
                    int(is_certified),
                    certification_token,
                    certified_at,
                    user_id,
                ),
            )
        row = conn.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()
    result = _row_to_dict(row)
    if result is None:  # pragma: no cover - defensive
        raise RuntimeError("upsert_user: user row missing after write")
    return result


def _find_id(
    conn: sqlite3.Connection, *, token: Optional[str], wallet_id: Optional[str]
) -> Optional[str]:
    if token:
        row = conn.execute("SELECT id FROM users WHERE token = ?", (token,)).fetchone()
        if row:
            return row["id"]
    if wallet_id:
        row = conn.execute(
            "SELECT id FROM users WHERE wallet_id = ?", (wallet_id,)
        ).fetchone()
        if row:
            return row["id"]
    return None


def get_user(user_id: str, path: Optional[str] = None) -> Optional[dict[str, Any]]:
    init_db(path)
    with _connect(path) as conn:
        row = conn.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()
    return _row_to_dict(row)


def get_user_by_token(token: str, path: Optional[str] = None) -> Optional[dict[str, Any]]:
    init_db(path)
    with _connect(path) as conn:
        row = conn.execute("SELECT * FROM users WHERE token = ?", (token,)).fetchone()
    return _row_to_dict(row)


def get_user_by_wallet(wallet_id: str, path: Optional[str] = None) -> Optional[dict[str, Any]]:
    init_db(path)
    with _connect(path) as conn:
        row = conn.execute(
            "SELECT * FROM users WHERE wallet_id = ?", (wallet_id,)
        ).fetchone()
    return _row_to_dict(row)


def get_user_for_auth(identifier: str, path: Optional[str] = None) -> Optional[dict[str, Any]]:
    """Resolve a caller by token first, then by wallet_id.

    Lets certified wallet users authenticate with their wallet id while
    keeping plain-token users working.
    """
    init_db(path)
    with _connect(path) as conn:
        row = conn.execute(
            "SELECT * FROM users WHERE token = ? OR wallet_id = ?",
            (identifier, identifier),
        ).fetchone()
    return _row_to_dict(row)


def certify_wallet(
    wallet_id: str,
    certification_token: Optional[str] = None,
    certified_at: Optional[str] = None,
    path: Optional[str] = None,
) -> dict[str, Any]:
    """Mark a wallet's user certified, creating the user if needed."""
    init_db(path)
    when = certified_at or _utcnow()
    with _connect(path) as conn:
        existing = conn.execute(
            "SELECT id FROM users WHERE wallet_id = ?", (wallet_id,)
        ).fetchone()
        if existing:
            conn.execute(
                """
                UPDATE users SET
                    is_certified = 1,
                    certification_token = COALESCE(?, certification_token),
                    certified_at = ?
                WHERE id = ?
                """,
                (certification_token, when, existing["id"]),
            )
            user_id = existing["id"]
        else:
            user_id = str(uuid.uuid4())
            conn.execute(
                """
                INSERT INTO users
                    (id, name, token, wallet_id, is_certified,
                     certification_token, certified_at)
                VALUES (?, '', NULL, ?, 1, ?, ?)
                """,
                (user_id, wallet_id, certification_token, when),
            )
        row = conn.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()
    result = _row_to_dict(row)
    if result is None:  # pragma: no cover - defensive
        raise RuntimeError("certify_wallet: user row missing after write")
    return result


def is_certified(identifier: str, path: Optional[str] = None) -> bool:
    """Check certification by wallet_id, token, or user id."""
    user = get_user_for_auth(identifier, path=path) or get_user(identifier, path=path)
    return bool(user and user.get("is_certified"))


# ---------------------------------------------------------------------------
# Ledger
# ---------------------------------------------------------------------------

def append_ledger(
    user_id: str,
    action: str,
    tx_id: str,
    timestamp: Optional[str] = None,
    path: Optional[str] = None,
) -> None:
    """Persist a ledger entry."""
    init_db(path)
    with _connect(path) as conn:
        conn.execute(
            "INSERT INTO ledger (user_id, action, tx_id, timestamp) VALUES (?, ?, ?, ?)",
            (user_id, action, tx_id, timestamp or _utcnow()),
        )


def list_ledger(user_id: Optional[str] = None, path: Optional[str] = None) -> list[dict[str, Any]]:
    init_db(path)
    with _connect(path) as conn:
        if user_id is None:
            rows = conn.execute(
                "SELECT * FROM ledger ORDER BY id ASC"
            ).fetchall()
        else:
            rows = conn.execute(
                "SELECT * FROM ledger WHERE user_id = ? ORDER BY id ASC", (user_id,)
            ).fetchall()
    return [dict(r) for r in rows]


# ---------------------------------------------------------------------------
# Payout idempotency
# ---------------------------------------------------------------------------

def get_payout(idempotency_key: str, path: Optional[str] = None) -> Optional[dict[str, Any]]:
    """Return an existing payout by idempotency key, or None."""
    init_db(path)
    with _connect(path) as conn:
        row = conn.execute(
            "SELECT * FROM payouts WHERE idempotency_key = ?", (idempotency_key,)
        ).fetchone()
    return dict(row) if row is not None else None


def record_payout(
    *,
    user_id: str,
    idempotency_key: str,
    amount: float,
    tx_id: str,
    status: str = "success",
    timestamp: Optional[str] = None,
    path: Optional[str] = None,
) -> bool:
    """Atomically record a payout. Returns False if key already used (no double-pay)."""
    init_db(path)
    with _connect(path) as conn:
        try:
            conn.execute(
                """
                INSERT INTO payouts
                    (user_id, idempotency_key, amount, tx_id, status, timestamp)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (user_id, idempotency_key, amount, tx_id, status, timestamp or _utcnow()),
            )
        except sqlite3.IntegrityError:
            return False
    return True


# ---------------------------------------------------------------------------
# Anti-gaming: observation replay / dedupe
# ---------------------------------------------------------------------------

def observation_exists(fingerprint: str, path: Optional[str] = None) -> bool:
    """True if an observation with this content fingerprint was already recorded."""
    init_db(path)
    with _connect(path) as conn:
        row = conn.execute(
            "SELECT 1 FROM observations WHERE fingerprint = ?", (fingerprint,)
        ).fetchone()
    return row is not None


def record_observation(
    *,
    user_id: str,
    fingerprint: str,
    photo_url: Optional[str] = None,
    gps_coordinates: Optional[list] = None,
    waste_type: Optional[str] = None,
    estimated_volume: Optional[float] = None,
    tx_id: Optional[str] = None,
    timestamp: Optional[str] = None,
    path: Optional[str] = None,
) -> bool:
    """Atomically claim an observation fingerprint.

    Returns True if recorded, False if it was already present (replay).
    Relies on UNIQUE(fingerprint) + single-writer SQLite.
    """
    init_db(path)
    lat = gps_coordinates[0] if gps_coordinates and len(gps_coordinates) >= 2 else None
    lng = gps_coordinates[1] if gps_coordinates and len(gps_coordinates) >= 2 else None
    with _connect(path) as conn:
        try:
            conn.execute(
                """
                INSERT INTO observations
                    (user_id, fingerprint, photo_url, gps_lat, gps_lng,
                     waste_type, estimated_volume, tx_id, timestamp)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    user_id,
                    fingerprint,
                    photo_url,
                    lat,
                    lng,
                    waste_type,
                    estimated_volume,
                    tx_id,
                    timestamp or _utcnow(),
                ),
            )
        except sqlite3.IntegrityError:
            return False
    return True


def set_observation_tx(fingerprint: str, tx_id: str, path: Optional[str] = None) -> None:
    init_db(path)
    with _connect(path) as conn:
        conn.execute(
            "UPDATE observations SET tx_id = ? WHERE fingerprint = ?",
            (tx_id, fingerprint),
        )


# ---------------------------------------------------------------------------
# Development seed (NOT used in production; kept for parity with the old
# hard-coded mock users and for tests).
# ---------------------------------------------------------------------------

def seed_demo_users(path: Optional[str] = None) -> None:
    """Insert the same demo users the old in-memory mock shipped.

    Alice: token 'token-abc-123', certified. Bob: token 'token-def-456', not.
    Development/test convenience only -- do not seed a real deployment.
    """
    init_db(path)
    with _connect(path) as conn:
        conn.execute(
            """
            INSERT OR IGNORE INTO users (id, name, token, is_certified)
            VALUES ('u1', 'Alice', 'token-abc-123', 1)
            """
        )
        conn.execute(
            """
            INSERT OR IGNORE INTO users (id, name, token, is_certified)
            VALUES ('u2', 'Bob', 'token-def-456', 0)
            """
        )
