"""
System health, notifications, and clinical/technical documentation metadata routes.
"""
from __future__ import annotations

from pathlib import Path

from flask import Blueprint, current_app, g, jsonify, make_response, request, send_file
from sqlalchemy import text

from app.extensions import db
from app.models import Notification
from app.services.model_loader import model_registry
from app.utils.security import require_auth

system_bp = Blueprint("system", __name__, url_prefix="/api/v1")

_EVAL_ASSETS_DIR = Path(__file__).resolve().parent.parent.parent.parent / "docs" / "evaluation_assets"
_ALLOWED_EVAL_ASSETS = {
    "performance_metrics.png": "Two-Step Pipeline Performance Metrics",
    "twostep_evaluation.png": "YOLOv8 vs Two-Step YOLOv8+XGBoost Evaluation",
    "final_predictions_comparison.png": "Sample Predictions Comparison",
    "confusion_matrix.png": "YOLOv8 Confusion Matrix",
    "confusion_matrix_normalized.png": "YOLOv8 Normalized Confusion Matrix",
    "BoxPR_curve.png": "Precision-Recall Curve",
    "BoxF1_curve.png": "F1-Confidence Curve",
    "BoxP_curve.png": "Precision-Confidence Curve",
    "BoxR_curve.png": "Recall-Confidence Curve",
    "class_distribution.png": "TN5000 Class Distribution",
    "split_distribution.png": "Train / Validation / Test Split",
    "bbox_area_analysis.png": "Bounding Box Area Analysis",
    "larger_size_distribution.png": "Nodule Size Distribution",
    "sample_images.png": "TN5000 Sample Ultrasound Images",
    "yolo_predictions.png": "YOLO Predictions Sample",
}


@system_bp.route("/health", methods=["GET"])
def health_check():
    db_ok = True
    try:
        db.session.execute(text("SELECT 1"))
    except Exception:
        db_ok = False

    bundle = model_registry.get_bundle(current_app.config["MODEL_DIRECTORY"])
    return (
        jsonify(
            {
                "status": "ok" if db_ok else "degraded",
                "database_connected": db_ok,
                "models_ready": bundle.ready,
                "missing_model_files": bundle.missing_files,
            }
        ),
        200 if db_ok else 503,
    )


@system_bp.route("/notifications", methods=["GET"])
@require_auth
def get_notifications():
    items = (
        Notification.query.filter_by(user_id=g.current_user.id)
        .order_by(Notification.created_at.desc())
        .limit(30)
        .all()
    )
    return (
        jsonify(
            {
                "notifications": [
                    {
                        "id": n.id,
                        "message": n.message,
                        "notification_type": n.notification_type,
                        "is_read": n.is_read,
                        "created_at": n.created_at.isoformat(),
                    }
                    for n in items
                ],
                "unread_count": sum(1 for n in items if not n.is_read),
            }
        ),
        200,
    )


@system_bp.route("/notifications/<int:notification_id>", methods=["PATCH"])
@require_auth
def mark_notification_read(notification_id: int):
    notif = db.session.get(Notification, notification_id)
    if not notif or notif.user_id != g.current_user.id:
        return jsonify({"error": "Notification not found."}), 404
    data = request.get_json(silent=True) or {}
    notif.is_read = bool(data.get("is_read", True))
    db.session.commit()
    return jsonify({"message": "Notification updated.", "is_read": notif.is_read}), 200


@system_bp.route("/models/evaluation", methods=["GET"])
def get_model_evaluation_metadata():
    available = []
    for fname, title in _ALLOWED_EVAL_ASSETS.items():
        if (_EVAL_ASSETS_DIR / fname).is_file():
            available.append(
                {
                    "filename": fname,
                    "title": title,
                    "url": f"/api/v1/models/evaluation-assets/{fname}",
                }
            )
    return (
        jsonify(
            {
                "dataset": "TN5000 Thyroid Ultrasound Dataset (5,000 images: 3,572 malignant, 1,428 benign)",
                "architecture": "Two-Step Pipeline: YOLOv8n Nodule Detector (conf=0.1, imgsz=640) -> 23 ROI & Geometry Features -> XGBoost Binary Classifier",
                "assets": available,
            }
        ),
        200,
    )


@system_bp.route("/models/evaluation-assets/<string:filename>", methods=["GET"])
def serve_evaluation_asset(filename: str):
    if filename not in _ALLOWED_EVAL_ASSETS:
        return jsonify({"error": "Evaluation asset not found."}), 404
    asset_path = (_EVAL_ASSETS_DIR / filename).resolve()
    if not asset_path.is_file() or asset_path.parent != _EVAL_ASSETS_DIR.resolve():
        return jsonify({"error": "Evaluation asset file unavailable."}), 404
    resp = make_response(send_file(asset_path))
    resp.headers["X-Content-Type-Options"] = "nosniff"
    resp.headers["Cache-Control"] = "public, max-age=3600"
    return resp

