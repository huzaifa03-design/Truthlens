import os
import sys
from pathlib import Path
import pytest
from fastapi.testclient import TestClient

BACKEND_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND_DIR))

# Use isolated test SQLite DB before importing app.database
TEST_DB_PATH = BACKEND_DIR / "tests" / "test_safenet.db"
os.environ["DATABASE_URL"] = f"sqlite:///{TEST_DB_PATH.as_posix()}"
os.environ["RATE_LIMIT_REQUESTS_PER_MINUTE"] = "1000"
os.environ["SAFENET_OFFLINE_TEST_MODE"] = "1"

from app.database import Base, SessionLocal, engine
from app.main import app
from app.services.seed_data import seed_database


@pytest.fixture(scope="session", autouse=True)
def setup_test_db():
    if TEST_DB_PATH.exists():
        TEST_DB_PATH.unlink()
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        seed_database(db)
    finally:
        db.close()
    yield
    engine.dispose()
    if TEST_DB_PATH.exists():
        TEST_DB_PATH.unlink()


@pytest.fixture()
def client():
    with TestClient(app) as c:
        yield c
