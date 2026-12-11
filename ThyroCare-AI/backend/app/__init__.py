"""
Flask application factory for ThyroCare AI.
"""
from __future__ import annotations

import logging
import os
from pathlib import Path

from dotenv import load_dotenv
from flask import Flask, jsonify
from werkzeug.exceptions import HTTPException

# Load environment variables from backend/.env before importing Config
_BACKEND_DIR = Path(__file__).resolve().parent.parent
load_dotenv(_BACKEND_DIR / ".env")

from app.config import Config
from app.extensions import cors, db, migrate
from app.routes.appointments import appointments_bp
from app.routes.auth import auth_bp
from app.routes.doctor import doctor_bp
from app.routes.patient import patient_bp
from app.routes.reports import reports_bp
from app.routes.scans import scans_bp
from app.routes.symptoms import symptoms_bp
from app.routes.system import system_bp
from app.services.model_loader import model_registry


def create_app(config_class: type | None = None) -> Flask:
    app = Flask(__name__)
    app.config.from_object(config_class or Config)

    # Configure structured logging
    if not app.logger.handlers:
        logging.basicConfig(
            level=logging.DEBUG if app.config.get("DEBUG") else logging.INFO,
            format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
        )

    # Ensure required private storage directories exist
    upload_dir = Path(app.config["UPLOAD_DIRECTORY"])
    (upload_dir / "originals").mkdir(parents=True, exist_ok=True)
    (upload_dir / "annotated").mkdir(parents=True, exist_ok=True)
    Path(app.config["MODEL_DIRECTORY"]).mkdir(parents=True, exist_ok=True)

    # Initialize extensions
    db.init_app(app)
    migrate.init_app(app, db)

    frontend_origin = app.config.get("FRONTEND_URL", "http://localhost:5173")
    allowed_origins = list(
        {
            frontend_origin,
            "http://localhost:5173",
            "http://127.0.0.1:5173",
            "http://localhost:4173",
            "http://127.0.0.1:4173",
        }
    )
    cors.init_app(
        app,
        resources={r"/api/*": {"origins": allowed_origins}},
        supports_credentials=True,
        allow_headers=["Content-Type", "X-CSRF-Token", "X-Admin-Verification-Key"],
        methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
    )

    # Register blueprints
    app.register_blueprint(auth_bp)
    app.register_blueprint(patient_bp)
    app.register_blueprint(doctor_bp)
    app.register_blueprint(scans_bp)
    app.register_blueprint(reports_bp)
    app.register_blueprint(appointments_bp)
    app.register_blueprint(symptoms_bp)
    app.register_blueprint(system_bp)

    # Security headers for API responses
    @app.after_request
    def add_security_headers(response):
        response.headers.setdefault("X-Content-Type-Options", "nosniff")
        response.headers.setdefault("X-Frame-Options", "DENY")
        response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
        return response

    # Clean JSON error handlers
    @app.errorhandler(413)
    def handle_file_too_large(_err):
        max_mb = app.config.get("MAX_UPLOAD_SIZE", 10 * 1024 * 1024) // (1024 * 1024)
        return jsonify({"error": f"Uploaded payload exceeds maximum size limit ({max_mb} MB)."}), 413

    @app.errorhandler(HTTPException)
    def handle_http_exception(err: HTTPException):
        return jsonify({"error": err.description or err.name}), err.code or 500

    @app.errorhandler(Exception)
    def handle_unexpected_exception(err: Exception):
        app.logger.exception("Unhandled server exception: %s", err)
        return jsonify({"error": "An unexpected internal server error occurred."}), 500

    # Import models and initialize schema for local SQLite / test environments
    with app.app_context():
        from app import models  # noqa: F401

        db.create_all()

        # Pre-load ML models on startup outside unit test runs (unless disabled)
        preload_flag = os.environ.get("PRELOAD_MODELS", "true").lower() == "true"
        if not app.config.get("TESTING") and preload_flag:
            model_registry.get_bundle(app.config["MODEL_DIRECTORY"])

    return app
