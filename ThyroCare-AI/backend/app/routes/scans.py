"""
Machine learning model readiness and ultrasound scan analysis/image serving routes.
Serves original and annotated medical images strictly through authenticated, authorized endpoints.
"""
from __future__ import annotations

import json
import secrets
from pathlib import Path

from flask import Blueprint, current_app, g, jsonify, make_response, request, send_file

from app.extensions import db
from app.models import (
    Detection,
    Doctor,
    MedicalReport,
    Notification,
    Patient,
    Prediction,
    RecordAccessPermission,
    UltrasoundScan,
)
from app.services.inference_pipeline import PipelineUnavailableError, run_inference_pipeline
from app.services.model_loader import model_registry
from app.utils.image_security import ImageValidationError, validate_and_save_ultrasound
from app.utils.security import ensure_aware, record_audit_log, require_auth, utcnow

scans_bp = Blueprint("scans", __name__, url_prefix="/api/v1")


def _can_access_scan(user, scan: UltrasoundScan) -> bool:
    if user.role == "patient":
        patient = Patient.query.filter_by(user_id=user.id).first()
        return bool(patient and scan.patient_id == patient.id)
    if user.role == "doctor":
        doctor = Doctor.query.filter_by(user_id=user.id).first()
        if not doctor or doctor.verification_status != "verified":
            return False
        if not scan.report:
            return False
        if scan.report.doctor_id == doctor.id:
            return True
        now = utcnow()
        perm = RecordAccessPermission.query.filter(
            RecordAccessPermission.report_id == scan.report.id,
            RecordAccessPermission.doctor_id == doctor.id,
            RecordAccessPermission.revoked_at.is_(None),
        ).first()
        if not perm:
            return False
        if perm.expires_at and ensure_aware(perm.expires_at) <= now:
            return False
        return True
    return False


def _serialize_scan_response(scan: UltrasoundScan) -> dict:
    pred = scan.prediction
    report = scan.report
    detections = [
        {
            "id": d.id,
            "bbox": d.get_bbox(),
            "yolo_class": d.yolo_class,
            "class_label": "Benign" if d.yolo_class == 0 else "Malignant",
            "yolo_confidence": d.yolo_confidence,
            "is_primary_detection": d.is_primary_detection,
        }
        for d in sorted(scan.detections, key=lambda item: item.yolo_confidence, reverse=True)
    ]

    xgb_label = None
    if pred:
        if scan.detection_count == 0 or pred.xgboost_prediction is None:
            xgb_label = "Inconclusive / Not Applicable"
        else:
            xgb_label = "Benign" if pred.xgboost_prediction == 0 else "Malignant"

    clinical_message = (
        "No nodule detected by the AI model."
        if scan.detection_count == 0
        else (report.ai_summary if report else "")
    )

    return {
        "scan_id": scan.id,
        "scan_code": scan.scan_code,
        "report_id": report.id if report else None,
        "report_code": report.report_code if report else None,
        "review_status": report.review_status if report else "pending_review",
        "processing_status": scan.processing_status,
        "created_at": scan.created_at.isoformat() if scan.created_at else None,
        "image_dimensions": {"width": scan.image_width, "height": scan.image_height},
        "detection_count": scan.detection_count,
        "detections": detections,
        "yolo_prediction": pred.yolo_prediction if pred else -1,
        "yolo_label": (
            "No nodule detected"
            if (not pred or pred.yolo_prediction == -1)
            else ("Benign" if pred.yolo_prediction == 0 else "Malignant")
        ),
        "yolo_confidence": pred.yolo_confidence if pred else 0.0,
        "xgboost_prediction": pred.xgboost_prediction if pred else None,
        "xgboost_label": xgb_label,
        "benign_probability": pred.benign_probability if pred else None,
        "malignant_probability": pred.malignant_probability if pred else None,
        "model_agreement": pred.model_agreement if pred else None,
        "model_version": pred.model_version if pred else None,
        "processing_duration": pred.processing_duration if pred else None,
        "clinical_message": clinical_message,
        "original_image_url": f"/api/v1/scans/{scan.id}/image",
        "annotated_image_url": f"/api/v1/scans/{scan.id}/annotated-image",
        "disclaimer": (
            "This AI-generated screening result is not a medical diagnosis. "
            "Clinical interpretation by a qualified healthcare professional is required."
        ),
    }


@scans_bp.route("/models/status", methods=["GET"])
def models_status():
    bundle = model_registry.get_bundle(current_app.config["MODEL_DIRECTORY"])
    status_dict = bundle.to_status_dict()
    return jsonify(status_dict), 200


@scans_bp.route("/scans/analyze", methods=["POST"])
@require_auth
def analyze_scan():
    user = g.current_user
    if user.role == "patient":
        patient = Patient.query.filter_by(user_id=user.id).first()
    elif user.role == "doctor":
        doctor = Doctor.query.filter_by(user_id=user.id).first()
        if not doctor or doctor.verification_status != "verified":
            return jsonify({"error": "Only verified doctors or patients can run ultrasound analysis."}), 403
        target_patient_id = request.form.get("patient_id", type=int)
        if not target_patient_id:
            return jsonify({"error": "patient_id is required when uploading as a doctor."}), 400
        # Ensure authorized relationship exists
        has_perm = RecordAccessPermission.query.filter_by(
            patient_id=target_patient_id, doctor_id=doctor.id, revoked_at=None
        ).first()
        if not has_perm:
            return jsonify({"error": "Forbidden: patient has not authorized clinical access."}), 403
        patient = db.session.get(Patient, target_patient_id)
    else:
        return jsonify({"error": "Forbidden role."}), 403

    if not patient:
        return jsonify({"error": "Patient profile not found."}), 404

    consent_raw = str(request.form.get("consent", "false")).strip().lower()
    if consent_raw not in ("true", "1", "yes", "on"):
        return jsonify({"error": "Patient screening consent confirmation is required."}), 400

    # Check model availability before accepting analysis
    bundle = model_registry.get_bundle(current_app.config["MODEL_DIRECTORY"])
    if not bundle.ready:
        return (
            jsonify(
                {
                    "error": "Real inference is disabled because required ML model dependencies are missing or invalid.",
                    "missing_files": bundle.missing_files,
                    "details": bundle.errors,
                }
            ),
            503,
        )

    upload_file = request.files.get("image")
    upload_root = Path(current_app.config["UPLOAD_DIRECTORY"])
    originals_dir = upload_root / "originals"
    annotated_dir = upload_root / "annotated"

    try:
        saved_name, orig_path, size_bytes, (img_w, img_h) = validate_and_save_ultrasound(
            upload_file,
            originals_dir=originals_dir,
            max_bytes=current_app.config["MAX_UPLOAD_SIZE"],
            min_dim=current_app.config["MIN_IMAGE_DIM"],
            max_dim=current_app.config["MAX_IMAGE_DIM"],
        )
    except ImageValidationError as exc:
        return jsonify({"error": str(exc)}), 400

    scan_code = f"SCN-{secrets.token_hex(4).upper()}"
    report_code = f"RPT-{secrets.token_hex(4).upper()}"
    annotated_path = str(annotated_dir / f"ann_{saved_name}")

    scan = UltrasoundScan(
        scan_code=scan_code,
        patient_id=patient.id,
        uploaded_by=user.id,
        original_filename=saved_name,
        original_image_path=orig_path,
        annotated_image_path=None,
        image_width=img_w,
        image_height=img_h,
        file_size_bytes=size_bytes,
        detection_count=0,
        processing_status="validating_image",
        patient_consent=True,
    )

    try:
        db.session.add(scan)
        db.session.flush()

        def _update_stage(stage: str) -> None:
            scan.processing_status = stage

        result = run_inference_pipeline(
            bundle=bundle,
            original_image_path=orig_path,
            annotated_output_path=annotated_path,
            stage_callback=_update_stage,
        )

        scan.annotated_image_path = result["annotated_image_path"]
        scan.detection_count = result["num_detections"]
        scan.processing_status = "completed"

        for det in result["detections"]:
            bbox_json = json.dumps(
                {
                    "xmin": round(det["xmin"], 2),
                    "ymin": round(det["ymin"], 2),
                    "xmax": round(det["xmax"], 2),
                    "ymax": round(det["ymax"], 2),
                    "width": round(det["bbox_width"], 2),
                    "height": round(det["bbox_height"], 2),
                }
            )
            db.session.add(
                Detection(
                    scan_id=scan.id,
                    bounding_box_coordinates=bbox_json,
                    yolo_class=det["yolo_class"],
                    yolo_confidence=det["yolo_confidence"],
                    is_primary_detection=det["is_primary_detection"],
                )
            )

        prediction = Prediction(
            scan_id=scan.id,
            yolo_prediction=result["yolo_prediction"],
            yolo_confidence=result["yolo_confidence"],
            xgboost_prediction=result["xgboost_prediction"],
            benign_probability=result["benign_probability"],
            malignant_probability=result["malignant_probability"],
            model_agreement=result["model_agreement"],
            feature_vector=json.dumps(
                {
                    "order": result["feature_names"],
                    "values": result["feature_vector"],
                    "named": result["feature_dict"],
                }
            ),
            model_version=result["model_version"],
            processing_duration=result["processing_duration"],
        )
        db.session.add(prediction)

        report = MedicalReport(
            report_code=report_code,
            scan_id=scan.id,
            patient_id=patient.id,
            ai_summary=result["clinical_message"],
            review_status="pending_review",
        )
        db.session.add(report)
        db.session.add(
            Notification(
                user_id=patient.user_id,
                message=f"Ultrasound screening {scan_code} completed. Report {report_code} is ready.",
                notification_type="screening",
            )
        )
        record_audit_log(user.id, "ultrasound_analyzed", "ultrasound_scan", scan_code)
        db.session.commit()
    except PipelineUnavailableError as exc:
        db.session.rollback()
        for p in (Path(orig_path), Path(annotated_path)):
            if p.is_file():
                p.unlink(missing_ok=True)
        return jsonify({"error": str(exc)}), 503
    except Exception as exc:
        db.session.rollback()
        for p in (Path(orig_path), Path(annotated_path)):
            if p.is_file():
                p.unlink(missing_ok=True)
        current_app.logger.exception("Inference pipeline failed")
        return jsonify({"error": f"Ultrasound analysis failed: {exc}"}), 500

    return jsonify(_serialize_scan_response(scan)), 201


@scans_bp.route("/scans/<int:scan_id>", methods=["GET"])
@require_auth
def get_scan(scan_id: int):
    scan = db.session.get(UltrasoundScan, scan_id)
    if not scan:
        return jsonify({"error": "Scan not found."}), 404
    if not _can_access_scan(g.current_user, scan):
        return jsonify({"error": "Forbidden: you do not have access to this scan."}), 403
    return jsonify(_serialize_scan_response(scan)), 200


@scans_bp.route("/scans/<int:scan_id>/status", methods=["GET"])
@require_auth
def get_scan_status(scan_id: int):
    scan = db.session.get(UltrasoundScan, scan_id)
    if not scan:
        return jsonify({"error": "Scan not found."}), 404
    if not _can_access_scan(g.current_user, scan):
        return jsonify({"error": "Forbidden."}), 403
    return (
        jsonify(
            {
                "scan_id": scan.id,
                "scan_code": scan.scan_code,
                "processing_status": scan.processing_status,
                "detection_count": scan.detection_count,
            }
        ),
        200,
    )


def _serve_private_image(path_str: str):
    p = Path(path_str) if path_str else None
    if not p or not p.is_file():
        return jsonify({"error": "Image file not found."}), 404
    resp = make_response(send_file(p))
    resp.headers["X-Content-Type-Options"] = "nosniff"
    resp.headers["Cache-Control"] = "private, no-store"
    return resp


@scans_bp.route("/scans/<int:scan_id>/image", methods=["GET"])
@require_auth
def get_scan_original_image(scan_id: int):
    scan = db.session.get(UltrasoundScan, scan_id)
    if not scan:
        return jsonify({"error": "Scan not found."}), 404
    if not _can_access_scan(g.current_user, scan):
        return jsonify({"error": "Forbidden: unauthorized image access."}), 403
    return _serve_private_image(scan.original_image_path)


@scans_bp.route("/scans/<int:scan_id>/annotated-image", methods=["GET"])
@require_auth
def get_scan_annotated_image(scan_id: int):
    scan = db.session.get(UltrasoundScan, scan_id)
    if not scan:
        return jsonify({"error": "Scan not found."}), 404
    if not _can_access_scan(g.current_user, scan):
        return jsonify({"error": "Forbidden: unauthorized image access."}), 403
    return _serve_private_image(scan.annotated_image_path)
