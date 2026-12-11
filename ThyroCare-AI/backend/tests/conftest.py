"""
Pytest fixtures for ThyroCare AI backend integration and ML pipeline tests.
"""
from __future__ import annotations

import io
import os
import sys
from pathlib import Path

import pytest
from PIL import Image

BACKEND_DIR = Path(__file__).resolve().parent.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app import create_app
from app.config import TestingConfig
from app.extensions import db
from app.services.model_loader import model_registry
from app.utils.security import reset_rate_limiter


@pytest.fixture()
def app(tmp_path):
    class LocalTestConfig(TestingConfig):
        UPLOAD_DIRECTORY = str(tmp_path / "private_uploads")
        MODEL_DIRECTORY = str(BACKEND_DIR / "models")
        ADMIN_VERIFICATION_KEY = "test-admin-key-123"

    reset_rate_limiter()
    os.environ["PRELOAD_MODELS"] = "false"
    application = create_app(LocalTestConfig)

    yield application

    with application.app_context():
        db.session.remove()
        db.drop_all()
    reset_rate_limiter()


@pytest.fixture()
def client(app):
    return app.test_client()


def make_png_bytes(width: int = 128, height: int = 128, color: tuple = (80, 90, 100)) -> bytes:
    buf = io.BytesIO()
    img = Image.new("RGB", (width, height), color=color)
    img.save(buf, format="PNG")
    return buf.getvalue()


def get_sample_tn5000_image() -> Path | None:
    candidate = BACKEND_DIR.parent.parent / "capstone dataset" / "TN5000_forReview" / "JPEGImages" / "000001.jpg"
    return candidate if candidate.is_file() else None
