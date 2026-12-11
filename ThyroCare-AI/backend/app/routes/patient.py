"""
Patient dashboard, profile, reports list, medical history, and data deletion routes.
"""
from __future__ import annotations

import json
from datetime import date
from pathlib import Path

from flask import Blueprint, g, jsonify, request

from app.extensions import db
from app.models import (
    Appointment,
    MedicalReport,
    Notification,
    Patient,
    RecordAccessPermission,
    SymptomAssessment,
    UltrasoundScan,
)
from app.utils.security import record_audit_log, require_role, sanitize_text, validate_phone

patient_bp = Blueprint("patient", __name__, url_prefix="/api/v1/patient")


def _serialize_report_summary(report: MedicalReport) -> dict:
    scan = report.scan
    pred = scan.prediction if scan else None
    doctor_user = report.doctor.user if report.doctor else None
    active_shares = [
        {
            "doctor_id": perm.doctor_id,
            "granted_at": perm.granted_at.isoformat() if perm.granted_at else None,
        }
        for perm in report.access_permissions
        if perm.revoked_at is None
    ]
    return {
        "id": report.id,
        "report_code": report.report_code,
        "scan_id": report.scan_id,
        "scan_code": scan.scan_code if scan else None,
        "detection_count": scan.detection_count if scan else 0,
        "yolo_prediction": pred.yolo_prediction if pred else None,
        "yolo_confidence": pred.yolo_confidence if pred else None,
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
        "review_status": report.review_status,
        "reviewed_at": report.reviewed_at.isoformat() if report.reviewed_at else None,
        "doctor_name": doctor_user.full_name if doctor_user else None,
        "doctor_code": report.doctor.doctor_code if report.doctor else None,
        "shared_with": active_shares,
        "created_at": report.created_at.isoformat() if report.created_at else None,
    }


@patient_bp.route("/dashboard", methods=["GET"])
@require_role("patient")
def patient_dashboard():
    patient = Patient.query.filter_by(user_id=g.current_user.id).first()
    if not patient:
        return jsonify({"error": "Patient profile not found."}), 404

    scans = UltrasoundScan.query.filter_by(patient_id=patient.id).order_by(UltrasoundScan.created_at.desc()).all()
    reports = MedicalReport.query.filter_by(patient_id=patient.id).order_by(MedicalReport.created_at.desc()).all()
    upcoming_appts = (
        Appointment.query.filter(
            Appointment.patient_id == patient.id,
            Appointment.status.in_(["requested", "confirmed"]),
            Appointment.appointment_date >= date.today(),
        )
        .order_by(Appointment.appointment_date.asc(), Appointment.appointment_time.asc())
        .all()
    )
    notifications = (
        Notification.query.filter_by(user_id=g.current_user.id)
        .order_by(Notification.created_at.desc())
        .limit(8)
        .all()
    )

    completed_screenings = sum(1 for s in scans if s.processing_status == "completed")
    awaiting_review = sum(1 for r in reports if r.review_status in ("pending_review", "under_review"))
    reviewed_reports = [r for r in reports if r.review_status in ("reviewed", "further_evaluation_recommended")]

    return (
        jsonify(
            {
                "patient": {
                    "id": patient.id,
                    "patient_code": patient.patient_code,
                    "full_name": g.current_user.full_name,
                    "email": g.current_user.email,
                },
                "stats": {
                    "total_scans": len(scans),
                    "completed_screenings": completed_screenings,
                    "reports_awaiting_review": awaiting_review,
                    "upcoming_appointments": len(upcoming_appts),
                },
                "recent_activity": [_serialize_report_summary(r) for r in reports[:5]],
                "latest_reviewed_report": _serialize_report_summary(reviewed_reports[0]) if reviewed_reports else None,
                "upcoming_appointments": [
                    {
                        "id": a.id,
                        "appointment_code": a.appointment_code,
                        "doctor_name": a.doctor.user.full_name,
                        "specialization": a.doctor.specialization,
                        "appointment_date": a.appointment_date.isoformat(),
                        "appointment_time": a.appointment_time,
                        "status": a.status,
                    }
                    for a in upcoming_appts[:5]
                ],
                "notifications": [
                    {
                        "id": n.id,
                        "message": n.message,
                        "notification_type": n.notification_type,
                        "is_read": n.is_read,
                        "created_at": n.created_at.isoformat(),
                    }
                    for n in notifications
                ],
            }
        ),
        200,
    )


@patient_bp.route("/profile", methods=["GET"])
@require_role("patient")
def get_patient_profile():
    patient = Patient.query.filter_by(user_id=g.current_user.id).first()
    if not patient:
        return jsonify({"error": "Patient profile not found."}), 404
    return (
        jsonify(
            {
                "full_name": g.current_user.full_name,
                "email": g.current_user.email,
                "phone": g.current_user.phone,
                "patient_code": patient.patient_code,
                "date_of_birth": patient.date_of_birth.isoformat() if patient.date_of_birth else None,
                "gender": patient.gender,
                "created_at": patient.created_at.isoformat() if patient.created_at else None,
            }
        ),
        200,
    )


@patient_bp.route("/profile", methods=["PATCH"])
@require_role("patient")
def update_patient_profile():
    patient = Patient.query.filter_by(user_id=g.current_user.id).first()
    if not patient:
        return jsonify({"error": "Patient profile not found."}), 404

    data = request.get_json(silent=True) or {}
    if "full_name" in data:
        full_name = sanitize_text(data.get("full_name"), 120)
        if len(full_name) < 2:
            return jsonify({"error": "Full name must be at least 2 characters."}), 400
        g.current_user.full_name = full_name

    if "phone" in data:
        phone = sanitize_text(data.get("phone"), 30)
        if not validate_phone(phone):
            return jsonify({"error": "Invalid mobile number."}), 400
        g.current_user.phone = phone

    if "gender" in data:
        patient.gender = sanitize_text(data.get("gender"), 32) or None

    if "date_of_birth" in data and data.get("date_of_birth"):
        try:
            dob = date.fromisoformat(str(data["date_of_birth"]))
            if dob >= date.today():
                return jsonify({"error": "Date of birth must be in the past."}), 400
            patient.date_of_birth = dob
        except ValueError:
            return jsonify({"error": "Invalid date_of_birth format."}), 400

    record_audit_log(g.current_user.id, "patient_profile_updated", "patient", patient.patient_code)
    db.session.commit()
    return jsonify({"message": "Profile updated successfully."}), 200


@patient_bp.route("/reports", methods=["GET"])
@require_role("patient")
def list_patient_reports():
    patient = Patient.query.filter_by(user_id=g.current_user.id).first()
    if not patient:
        return jsonify({"error": "Patient profile not found."}), 404

    reports = MedicalReport.query.filter_by(patient_id=patient.id).order_by(MedicalReport.created_at.desc()).all()
    return jsonify({"reports": [_serialize_report_summary(r) for r in reports]}), 200


@patient_bp.route("/history", methods=["GET"])
@require_role("patient")
def get_patient_history():
    patient = Patient.query.filter_by(user_id=g.current_user.id).first()
    if not patient:
        return jsonify({"error": "Patient profile not found."}), 404

    reports = MedicalReport.query.filter_by(patient_id=patient.id).order_by(MedicalReport.created_at.desc()).all()
    symptoms = SymptomAssessment.query.filter_by(patient_id=patient.id).order_by(SymptomAssessment.created_at.desc()).all()
    appointments = Appointment.query.filter_by(patient_id=patient.id).order_by(Appointment.appointment_date.desc()).all()

    return (
        jsonify(
            {
                "reports": [_serialize_report_summary(r) for r in reports],
                "symptom_assessments": [
                    {
                        "id": s.id,
                        "selected_symptoms": json.loads(s.selected_symptoms),
                        "symptom_duration": s.symptom_duration,
                        "assessment_score": s.assessment_score,
                        "severity": s.severity,
                        "urgent_flag": s.urgent_flag,
                        "created_at": s.created_at.isoformat(),
                    }
                    for s in symptoms
                ],
                "appointments": [
                    {
                        "id": a.id,
                        "appointment_code": a.appointment_code,
                        "doctor_name": a.doctor.user.full_name,
                        "specialization": a.doctor.specialization,
                        "appointment_date": a.appointment_date.isoformat(),
                        "appointment_time": a.appointment_time,
                        "status": a.status,
                    }
                    for a in appointments
                ],
            }
        ),
        200,
    )


@patient_bp.route("/scans/<int:scan_id>", methods=["DELETE"])
@require_role("patient")
def delete_patient_scan(scan_id: int):
    """Patient-initiated data deletion mechanism removing scan, report, and private files."""
    patient = Patient.query.filter_by(user_id=g.current_user.id).first()
    if not patient:
        return jsonify({"error": "Patient profile not found."}), 404

    scan = db.session.get(UltrasoundScan, scan_id)
    if not scan or scan.patient_id != patient.id:
        return jsonify({"error": "Scan not found."}), 404

    orig_path = Path(scan.original_image_path) if scan.original_image_path else None
    ann_path = Path(scan.annotated_image_path) if scan.annotated_image_path else None

    try:
        record_audit_log(g.current_user.id, "patient_deleted_scan", "ultrasound_scan", scan.scan_code)
        db.session.delete(scan)
        db.session.commit()
    except Exception:
        db.session.rollback()
        return jsonify({"error": "Failed to delete scan record."}), 500

    for p in (orig_path, ann_path):
        if p and p.is_file():
            try:
                p.unlink()
            except OSError:
                pass

    return jsonify({"message": "Scan and associated screening report deleted."}), 200
