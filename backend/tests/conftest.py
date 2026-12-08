import os
import sys
import shutil
import tempfile
from pathlib import Path
import pytest
from dotenv import load_dotenv

# Ensure backend directory and project root are in sys.path for test discovery
BACKEND_DIR = Path(__file__).resolve().parent.parent
PROJECT_ROOT = BACKEND_DIR.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

load_dotenv(PROJECT_ROOT / ".env")

# Create an isolated temporary SQLite database for the entire pytest session so
# tests NEVER write into clinical_doc_dev.db.
_TEST_DB_DIR = Path(tempfile.mkdtemp(prefix="clinical_doc_test_"))
_TEST_DB_PATH = _TEST_DB_DIR / "clinical_doc_test.db"
os.environ["DATABASE_URL"] = f"sqlite:///{_TEST_DB_PATH}"
os.environ.setdefault("SEED_ADMIN_PASSWORD", "TestAdmin@123")
os.environ.setdefault("SEED_CLINICIAN_PASSWORD", "TestClinician@123")

from app import create_app
from app.config import TestingConfig
from app.models.database import db


@pytest.fixture(scope="session", autouse=True)
def isolated_test_database():
    """Configures and seeds a temporary SQLite database for the test session."""
    db.configure_from_url(f"sqlite:///{_TEST_DB_PATH}")
    db.init_schema_and_seed()
    yield _TEST_DB_PATH
    shutil.rmtree(_TEST_DB_DIR, ignore_errors=True)


@pytest.fixture
def app():
    """Create and configure a new app instance for each test."""
    application = create_app(TestingConfig())
    yield application


@pytest.fixture
def client(app):
    """A test client for the app."""
    return app.test_client()
