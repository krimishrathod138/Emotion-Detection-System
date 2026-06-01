"""
config.py
=========
Centralised application configuration.

Configuration is environment-driven (12-factor app style). Values are read
from environment variables / a local `.env` file, with safe defaults for
development. Select the active config with the FLASK_CONFIG env var
(development | production | testing). Default is "development".
"""

import os
from datetime import timedelta

from dotenv import load_dotenv

# Load variables from a local .env file if present (no error if missing).
BASE_DIR = os.path.abspath(os.path.dirname(__file__))
load_dotenv(os.path.join(BASE_DIR, ".env"))


class BaseConfig:
    """Settings shared by every environment."""

    # --- Core security ---
    SECRET_KEY = os.environ.get("SECRET_KEY", "dev-secret-change-me-in-production")
    JWT_SECRET_KEY = os.environ.get("JWT_SECRET_KEY", SECRET_KEY)
    JWT_EXPIRES_HOURS = int(os.environ.get("JWT_EXPIRES_HOURS", "12"))

    # --- Sessions / cookies ---
    PERMANENT_SESSION_LIFETIME = timedelta(days=7)
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"
    REMEMBER_COOKIE_HTTPONLY = True

    # --- CSRF (Flask-WTF) ---
    WTF_CSRF_ENABLED = True
    WTF_CSRF_TIME_LIMIT = None  # token valid for the whole session

    # --- SQLAlchemy ---
    # Default: SQLite stored in /database/emotion.db
    # To use MySQL set DATABASE_URL, e.g.:
    #   mysql+pymysql://user:password@localhost:3306/emotion_db
    SQLALCHEMY_DATABASE_URI = os.environ.get(
        "DATABASE_URL",
        "sqlite:///" + os.path.join(BASE_DIR, "database", "emotion.db"),
    )
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SQLALCHEMY_ENGINE_OPTIONS = {"pool_pre_ping": True}

    # --- File uploads ---
    UPLOAD_FOLDER = os.path.join(BASE_DIR, "static", "uploads")
    MAX_CONTENT_LENGTH = 16 * 1024 * 1024  # 16 MB
    ALLOWED_EXTENSIONS = {"png", "jpg", "jpeg", "bmp", "webp"}

    # --- AI model paths ---
    MODEL_PATH = os.path.join(BASE_DIR, "models", "emotion_model.h5")
    HAARCASCADE_PATH = os.path.join(BASE_DIR, "models", "haarcascade.xml")

    # Emotion classes — order MUST match the training label order (FER2013).
    EMOTION_LABELS = ["Angry", "Disgust", "Fear", "Happy", "Sad", "Surprise", "Neutral"]

    # --- Default admin (auto-seeded on first run) ---
    ADMIN_EMAIL = os.environ.get("ADMIN_EMAIL", "admin@emotion.ai")
    ADMIN_PASSWORD = os.environ.get("ADMIN_PASSWORD", "Admin@123")
    ADMIN_NAME = os.environ.get("ADMIN_NAME", "System Administrator")

    # --- Email (optional report sharing) ---
    MAIL_SERVER = os.environ.get("MAIL_SERVER", "smtp.gmail.com")
    MAIL_PORT = int(os.environ.get("MAIL_PORT", "587"))
    MAIL_USERNAME = os.environ.get("MAIL_USERNAME", "")
    MAIL_PASSWORD = os.environ.get("MAIL_PASSWORD", "")
    MAIL_USE_TLS = True


class DevelopmentConfig(BaseConfig):
    DEBUG = True
    SESSION_COOKIE_SECURE = False


class ProductionConfig(BaseConfig):
    DEBUG = False
    SESSION_COOKIE_SECURE = True  # requires HTTPS
    REMEMBER_COOKIE_SECURE = True


class TestingConfig(BaseConfig):
    TESTING = True
    DEBUG = True
    WTF_CSRF_ENABLED = False
    SQLALCHEMY_DATABASE_URI = "sqlite:///:memory:"


config_by_name = {
    "development": DevelopmentConfig,
    "production": ProductionConfig,
    "testing": TestingConfig,
}


def get_config():
    """Return the config class selected by the FLASK_CONFIG env var."""
    name = os.environ.get("FLASK_CONFIG", "development").lower()
    return config_by_name.get(name, DevelopmentConfig)
