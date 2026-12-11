"""
Medical report detail, PDF download, and explicit patient-to-doctor sharing routes.
"""
from __future__ import annotations

import json

from flask import Blueprint, g, jsonify, make_response, request

from app.extensions import db
from app.models import (
    Doctor,
    MedicalReport,
    Notification,
    Patient,
    RecordAccessPermission,
    SymptomAssessment,
)
from app.services.report_generator import generate_screening_pdf
from app.utils.security import ensure_aware, record_audit_log, require_auth, require_role, utcnow

reports_bp = Blueprint("reports", __name__, url_prefix="/api/v1/reports")


def _can_view_report(user, report: MedicalReport) -> bool:
    if user.role == "patient":
        patient = Patient.query.filter_by(user_id=user.id).first()
        return bool(patient and report.patient_id == patient.id)
    if user.role == "doctor":
        doctor = Doctor.query.filter_by(user_id=user.id).first()
        if not doctor or doctor.verification_status != "verified":
            return False
        if report.doctor_id == doctor.id:
            return True
        now = utcnow()
        perm = RecordAccessPermission.query.filter(
            RecordAccessPermission.report_id == report.id,
            RecordAccessPermission.doctor_id == doctor.id,
            RecordAccessPermission.revoked_at.is_(None),
        ).first()
        if not perm:
            return False
        if perm.expires_at and ensure_aware(perm.expires_at) <= now:
            return False
        return True
    return False


def _build_full_report_payload(report: MedicalReport, include_patient_symptoms: bool = False) -> dict:
    scan = report.scan
    pred = scan.prediction if scan else None
    patient = report.patient
    patient_user = patient.user if patient else None
    doctor_user = report.doctor.user if report.doctor else None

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
    ] if scan else []

    active_shares = [
        {
            "doctor_id": perm.doctor_id,
            "doctor_name": perm.report.doctor.user.full_name if perm.report and perm.report.doctor and perm.report.doctor.id == perm.doctor_id else (
                db.session.get(Doctor, perm.doctor_id).user.full_name if db.session.get(Doctor, perm.doctor_id) else "Doctor"
            ),
            "granted_at": perm.granted_at.isoformat() if perm.granted_at else None,
        }
        for perm in report.access_permissions
        if perm.revoked_at is None
    ]

    payload = {
        "id": report.id,
        "report_code": report.report_code,
        "scan_id": report.scan_id,
        "scan_code": scan.scan_code if scan else None,
        "patient_id": report.patient_id,
        "patient_code": patient.patient_code if patient else None,
        "patient_name": patient_user.full_name if patient_user else None,
        "patient_dob": patient.date_of_birth.isoformat() if patient and patient.date_of_birth else None,
        "patient_gender": patient.gender if patient else None,
        "detection_count": scan.detection_count if scan else 0,
        "detections": detections,
        "yolo_prediction": pred.yolo_prediction if pred else -1,
        "yolo_confidence": pred.yolo_confidence if pred else 0.0,
        "xgboost_prediction": pred.xgboost_prediction if pred else None,
        "benign_probability": pred.benign_probability if pred else None,
        "malignant_probability": pred.malignant_probability if pred else None,
        "model_agreement": pred.model_agreement if pred else None,
        "model_version": pred.model_version if pred else None,
        "processing_duration": pred.processing_duration if pred else None,
        "ai_summary": report.ai_summary,
        "clinical_observations": report.clinical_observations,
        "doctor_interpretation": report.doctor_interpretation,
        "additional_recommendations": report.additional_recommendations,
        "follow_up_date": report.follow_up_date.isoformat() if report.follow_up_date else None,
        "doctor_notes": report.doctor_notes,
        "review_status": report.review_status,
        "reviewed_at": report.reviewed_at.isoformat() if report.reviewed_at else None,
        "reviewed_at_display": report.reviewed_at.strftime("%Y-%m-%d %H:%M UTC") if report.reviewed_at else "Pending",
        "doctor_id": report.doctor_id,
        "doctor_name": doctor_user.full_name if doctor_user else None,
        "doctor_code": report.doctor.doctor_code if report.doctor else None,
        "revision_history": json.loads(report.revision_history or "[]"),
        "shared_with": active_shares,
        "original_image_url": f"/api/v1/scans/{scan.id}/image" if scan else None,
        "annotated_image_url": f"/api/v1/scans/{scan.id}/annotated-image" if scan else None,
        "original_image_path": scan.original_image_path if scan else "",
        "annotated_image_path": scan.annotated_image_path if scan else "",
        "created_at": report.created_at.isoformat() if report.created_at else None,
        "created_at_display": report.created_at.strftime("%Y-%m-%d %H:%M UTC") if report.created_at else "N/A",
        "disclaimer": (
            "This AI-generated screening result is not a medical diagnosis. "
            "Clinical interpretation by a qualified healthcare professional is required."
        ),
    }

    if include_patient_symptoms and patient:
        assessments = (
            SymptomAssessment.query.filter_by(patient_id=patient.id)
            .order_by(SymptomAssessment.created_at.desc())
            .limit(10)
            .all()
        )
        payload["symptom_assessments"] = [
            {
                "id": s.id,
                "selected_symptoms": json.loads(s.selected_symptoms),
                "symptom_duration": s.symptom_duration,
                "assessment_score": s.assessment_score,
                "severity": s.severity,
                "urgent_flag": s.urgent_flag,
                "created_at": s.created_at.isoformat(),
            }
            for s in assessments
        ]

    return payload


@reports_bp.route("/<int:report_id>", methods=["GET"])
@require_auth
def get_report_detail(report_id: int):
    report = db.session.get(MedicalReport, report_id)
    if not report:
        return jsonify({"error": "Report not found."}), 404
    if not _can_view_report(g.current_user, report):
        return jsonify({"error": "Forbidden: you do not have permission to view this report."}), 403

    payload = _build_full_report_payload(report, include_patient_symptoms=True)
    # Remove server filesystem paths from API response
    payload.pop("original_image_path", None)
    payload.pop("annotated_image_path", None)
    return jsonify({"report": payload}), 200


@reports_bp.route("/<int:report_id>/download", methods=["GET"])
@require_auth
def download_report_pdf(report_id: int):
    report = db.session.get(MedicalReport, report_id)
    if not report:
        return jsonify({"error": "Report not found."}), 404
    if not _can_view_report(g.current_user, report):
        return jsonify({"error": "Forbidden: unauthorized PDF download."}), 403

    payload = _build_full_report_payload(report)
    pdf_bytes = generate_screening_pdf(payload)
    record_audit_log(g.current_user.id, "report_pdf_downloaded", "medical_report", report.report_code)
    db.session.commit()

    resp = make_response(pdf_bytes)
    resp.headers["Content-Type"] = "application/pdf"
    resp.headers["Content-Disposition"] = f'attachment; filename="ThyroCare_{report.report_code}.pdf"'
    resp.headers["X-Content-Type-Options"] = "nosniff"
    return resp


@reports_bp.route("/<int:report_id>/share", methods=["POST"])
@require_role("patient")
def share_report_with_doctor(report_id: int):
    patient = Patient.query.filter_by(user_id=g.current_user.id).first()
    if not patient:
        return jsonify({"error": "Patient profile not found."}), 404

    report = db.session.get(MedicalReport, report_id)
    if not report or report.patient_id != patient.id:
        return jsonify({"error": "Report not found."}), 404

    data = request.get_json(silent=True) or {}
    doctor_id = data.get("doctor_id")
    if not doctor_id:
        return jsonify({"error": "doctor_id is required."}), 400

    doctor = db.session.get(Doctor, int(doctor_id))
    if not doctor or doctor.verification_status != "verified":
        return jsonify({"error": "Reports can only be shared with verified doctors."}), 400

    existing = RecordAccessPermission.query.filter_by(
        patient_id=patient.id,
        doctor_id=doctor.id,
        report_id=report.id,
        revoked_at=None,
    ).first()
    if existing:
        return jsonify({"message": "Report is already shared with this doctor."}), 200

    perm = RecordAccessPermission(
        patient_id=patient.id,
        doctor_id=doctor.id,
        report_id=report.id,
        granted_at=utcnow(),
    )
    db.session.add(perm)
    if report.doctor_id is None:
        report.doctor_id = doctor.id

    db.session.add(
        Notification(
            user_id=doctor.user_id,
            message=f"Patient {g.current_user.full_name} ({patient.patient_code}) shared screening report {report.report_code} with you.",
            notification_type="report_shared",
        )
    )
    record_audit_log(g.current_user.id, "report_shared", "medical_report", report.report_code, f"doctor_id={doctor.id}")
    db.session.commit()

    return jsonify({"message": f"Report shared with Dr. {doctor.user.full_name}."}), 201


@reports_bp.route("/<int:report_id>/share/<int:doctor_id>", methods=["DELETE"])
@require_role("patient")
def revoke_report_share(report_id: int, doctor_id: int):
    patient = Patient.query.filter_by(user_id=g.current_user.id).first()
    if not patient:
        return jsonify({"error": "Patient profile not found."}), 404

    report = db.session.get(MedicalReport, report_id)
    if not report or report.patient_id != patient.id:
        return jsonify({"error": "Report not found."}), 404

    perms = RecordAccessPermission.query.filter_by(
        patient_id=patient.id,
        doctor_id=doctor_id,
        report_id=report.id,
        revoked_at=None,
    ).all()
    if not perms:
        return jsonify({"error": "Active sharing permission not found."}), 404

    now = utcnow()
    for p in perms:
        p.revoked_at = now
    if report.doctor_id == doctor_id:
        report.doctor_id = None

    record_audit_log(g.current_user.id, "report_share_revoked", "medical_report", report.report_code, f"doctor_id={doctor_id}")
    db.session.commit()
    return jsonify({"message": "Doctor access revoked."}), 200
