import pytest

from src.api import persistence


@pytest.fixture(autouse=True)
def reset_db(tmp_path, monkeypatch):
    """Give each test a fresh, temporary SQLite database seeded with demo users."""
    db_file = tmp_path / "test_darya.sqlite3"
    monkeypatch.setenv("DARYA_DB_PATH", str(db_file))
    persistence.init_db(str(db_file))
    persistence.seed_demo_users(str(db_file))
    yield
