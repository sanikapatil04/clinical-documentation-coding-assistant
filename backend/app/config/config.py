"""
Configuration module for the Clinical Documentation & Medical Coding Assistant backend.
Loads settings from the root .env file.
"""

import os
import secrets
from pathlib import Path
from dotenv import load_dotenv

# Locate the root directory containing the .env file
# backend/app/config/config.py -> backend/app/config -> backend/app -> backend -> root
BACKEND_DIR = Path(__file__).resolve().parent.parent.parent
ROOT_DIR = BACKEND_DIR.parent

# Load .env file from root directory if it exists, otherwise fallback to local .env
env_path = ROOT_DIR / ".env"
if env_path.exists():
    load_dotenv(dotenv_path=env_path)
else:
    load_dotenv()

_EPHEMERAL_DEV_SECRET = secrets.token_hex(32)


class Config:
    """Base configuration settings."""
    SECRET_KEY = os.getenv("SECRET_KEY") or _EPHEMERAL_DEV_SECRET
    FLASK_ENV = os.getenv("FLASK_ENV", "development")
    DEBUG = False
    TESTING = False

    # Server settings
    BACKEND_HOST = os.getenv("BACKEND_HOST", "127.0.0.1")
    BACKEND_PORT = int(os.getenv("BACKEND_PORT", 5000))
    FRONTEND_PORT = int(os.getenv("FRONTEND_PORT", 5173))

    # CORS: comma-separated allowed origins ("*" only acceptable for local dev)
    CORS_ORIGINS = os.getenv("CORS_ORIGINS", "*")

    # Auth token lifetime (seconds)
    TOKEN_EXPIRY_SECONDS = int(os.getenv("TOKEN_EXPIRY_SECONDS", str(86400 * 7)))

    # Login rate limiting
    LOGIN_RATE_LIMIT = int(os.getenv("LOGIN_RATE_LIMIT", "10"))  # attempts per window
    LOGIN_RATE_WINDOW = int(os.getenv("LOGIN_RATE_WINDOW", "300"))  # seconds

    # Database connection settings (SQLite default; configurable via DATABASE_URL)
    DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///clinical_doc_dev.db")
    DB_HOST = os.getenv("DB_HOST", "localhost")
    DB_PORT = int(os.getenv("DB_PORT", 5433))
    DB_NAME = os.getenv("DB_NAME", "clinical_doc_db")
    DB_USER = os.getenv("DB_USER", "clinical_user")
    DB_PASSWORD = os.getenv("DB_PASSWORD", "")

    # Machine Learning model artifact path
    MODEL_PATH = os.getenv("MODEL_PATH", str(ROOT_DIR / "ml" / "models" / "baseline_model.joblib"))

    @property
    def database_uri(self) -> str:
        """Return configured database URI (SQLite, PostgreSQL, or MySQL)."""
        return self.DATABASE_URL

    def validate(self):
        """Validates required environment configuration for the active environment."""
        errors = []
        if self.FLASK_ENV == "production":
            env_secret = os.getenv("SECRET_KEY", "")
            if not env_secret or env_secret.startswith("replace-with"):
                errors.append("SECRET_KEY must be set to a strong random value in production.")
            if self.CORS_ORIGINS == "*":
                errors.append("CORS_ORIGINS must list explicit frontend origins in production (not '*').")
            if self.DEBUG or os.getenv("FLASK_DEBUG", "0") in ("1", "true", "True"):
                errors.append("Debug mode must be disabled in production.")
        if errors:
            raise RuntimeError("Invalid production configuration: " + " ".join(errors))
        return True


class DevelopmentConfig(Config):
    """Development environment configuration."""
    DEBUG = True


class TestingConfig(Config):
    """Testing environment configuration."""
    TESTING = True
    DEBUG = True
    DB_NAME = "clinical_doc_test_db"


class ProductionConfig(Config):
    """Production environment configuration."""
    DEBUG = False
    TESTING = False
    CORS_ORIGINS = os.getenv("CORS_ORIGINS", "")


CONFIG_MAP = {
    "development": DevelopmentConfig,
    "testing": TestingConfig,
    "production": ProductionConfig,
}


def get_config(env_name: str | None = None) -> Config:
    """Retrieve configuration instance based on environment name or FLASK_ENV."""
    if env_name is None:
        env_name = os.getenv("FLASK_ENV", "development").lower()
    config_cls = CONFIG_MAP.get(env_name, DevelopmentConfig)
    return config_cls()
