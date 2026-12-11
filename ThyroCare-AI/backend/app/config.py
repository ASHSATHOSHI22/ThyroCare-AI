"""
Application configuration for ThyroCare AI backend.
Supports local Windows development (SQLite, HTTP cookies) and production (PostgreSQL, HTTPS cookies).
"""
from __future__ import annotations

import os
import secrets
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent


class Config:
    APP_ENV = os.environ.get("APP_ENV", "development").lower()
    DEBUG = os.environ.get("FLASK_DEBUG", "false").lower() == "true"

    # Secret key (auto-generated ephemeral fallback only for dev; set SECRET_KEY in .env)
    SECRET_KEY = os.environ.get("SECRET_KEY") or secrets.token_hex(32)

    # Database: SQLite locally, PostgreSQL via DATABASE_URL in production
    _default_db = f"sqlite:///{(BASE_DIR / 'thyrocare_dev.db').as_posix()}"
    SQLALCHEMY_DATABASE_URI = os.environ.get("DATABASE_URL") or _default_db
    SQLALCHEMY_TRACK_MODIFICATIONS = False

    # Directories
    MODEL_DIRECTORY = os.environ.get("MODEL_DIRECTORY") or str(BASE_DIR / "models")
    UPLOAD_DIRECTORY = os.environ.get("UPLOAD_DIRECTORY") or str(BASE_DIR / "private_uploads")

    # Upload limits
    MAX_UPLOAD_SIZE = int(os.environ.get("MAX_UPLOAD_SIZE", str(10 * 1024 * 1024)))
    MAX_CONTENT_LENGTH = MAX_UPLOAD_SIZE + (1024 * 1024)
    MIN_IMAGE_DIM = int(os.environ.get("MIN_IMAGE_DIM", "32"))
    MAX_IMAGE_DIM = int(os.environ.get("MAX_IMAGE_DIM", "4096"))

    # Cookie & session security
    SESSION_COOKIE_NAME = os.environ.get("SESSION_COOKIE_NAME", "thyrocare_session")
    SESSION_EXPIRATION = int(os.environ.get("SESSION_EXPIRATION", "28800"))  # 8 hours standard
    REMEMBER_ME_EXPIRATION = int(os.environ.get("REMEMBER_ME_EXPIRATION", str(7 * 24 * 3600)))  # 7 days
    PASSWORD_RESET_EXPIRATION = int(os.environ.get("PASSWORD_RESET_EXPIRATION", "1800"))  # 30 minutes
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = os.environ.get("SESSION_COOKIE_SAMESITE", "Lax")
    SESSION_COOKIE_SECURE = (
        os.environ.get("SESSION_COOKIE_SECURE", "").lower() == "true"
        if os.environ.get("SESSION_COOKIE_SECURE")
        else (APP_ENV == "production")
    )

    # CORS
    FRONTEND_URL = os.environ.get("FRONTEND_URL", "http://localhost:5173")

    # Login rate limiting
    LOGIN_RATE_LIMIT_MAX_ATTEMPTS = int(os.environ.get("LOGIN_RATE_LIMIT_MAX_ATTEMPTS", "5"))
    LOGIN_RATE_LIMIT_WINDOW_SECONDS = int(os.environ.get("LOGIN_RATE_LIMIT_WINDOW_SECONDS", "300"))

    # Data retention (days)
    SCAN_RETENTION_DAYS = int(os.environ.get("SCAN_RETENTION_DAYS", "365"))

    # Academic prototype admin verification key (optional env override; never exposed to frontend)
    ADMIN_VERIFICATION_KEY = os.environ.get("ADMIN_VERIFICATION_KEY", "")


class TestingConfig(Config):
    TESTING = True
    APP_ENV = "testing"
    SQLALCHEMY_DATABASE_URI = "sqlite:///:memory:"
    SESSION_COOKIE_SECURE = False
    LOGIN_RATE_LIMIT_MAX_ATTEMPTS = 5
    LOGIN_RATE_LIMIT_WINDOW_SECONDS = 60
