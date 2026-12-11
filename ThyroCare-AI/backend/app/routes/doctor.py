"""
Doctor dashboard, profile, authorized patients, and clinical review workflow routes.
Unverified doctors are strictly blocked from accessing patient medical records.
"""
from __future__ import annotations

import json
from datetime import date

from flask import Blueprint, g, jsonify, request

from app.extensions import db
from app.models import (
    Appointment,
    Doctor,
    MedicalReport,
    Notification,
    Patient,
    RecordAccessPermission,
    SymptomAssessment,
)
from app.utils.security import (
    ensure_aware,
    record_audit_log,
    require_role,
    require_verified_doctor,
    sanitize_text,
    utcnow,
    validate_phone,
)

doctor_bp = Blueprint("doctor", __name__, url_prefix="/api/v1/doctor")

ALLOWED_REVIEW_STATUSES = {
    "pending_review",
    "under_review",
    "reviewed",
    "further_evaluation_recommended",
}


def _authorized_report_ids_for_doctor(doctor: Doctor) -> list[int]:
    now = utcnow()
    perms = RecordAccessPermission.query.filter(
        RecordAccessPermission.doctor_id == doctor.id,
        RecordAccessPermission.revoked_at.is_(None),
    ).all()
    ids = set()
    for p in perms:
        if p.expires_at and ensure_aware(p.expires_at) <= now:
            continue
        ids.add(p.report_id)
    assigned = MedicalReport.query.filter_by(doctor_id=doctor.id).all()
    for r in assigned:
        ids.add(r.id)
    return list(ids)


def _serialize_doctor_report_item(report: MedicalReport) -> dict:
    scan = report.scan
    pred = scan.prediction if scan else None
    patient = report.patient
    patient_user = patient.user if patient else None
    return {
        "id": report.id,
        "report_code": report.report_code,
        "scan_id": report.scan_id,
        "scan_code": scan.scan_code if scan else None,
        "patient_id": report.patient_id,
        "patient_code": patient.patient_code if patient else None,
        "patient_name": patient_user.full_name if patient_user else None,
        "patient_gender": patient.gender if patient else None,
        "patient_dob": patient.date_of_birth.isoformat() if patient and patient.date_of_birth else None,
        "detection_count": scan.detection_count if scan else 0,
        "yolo_prediction": pred.yolo_prediction if pred else -1,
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
        "doctor_notes": report.doctor_notes,
        "review_status": report.review_status,
        "reviewed_at": report.reviewed_at.isoformat() if report.reviewed_at else None,
        "revision_history": json.loads(report.revision_history or "[]"),
        "created_at": report.created_at.isoformat() if report.created_at else None,
    }


@doctor_bp.route("/dashboard", methods=["GET"])
@require_role("doctor")
def doctor_dashboard():
    doctor = Doctor.query.filter_by(user_id=g.current_user.id).first()
    if not doctor:
        return jsonify({"error": "Doctor profile not found."}), 404

    notifications = (
        Notification.query.filter_by(user_id=g.current_user.id)
        .order_by(Notification.created_at.desc())
        .limit(8)
        .all()
    )

    if doctor.verification_status != "verified":
        return (
            jsonify(
                {
                    "doctor": {
                        "id": doctor.id,
                        "doctor_code": doctor.doctor_code,
                        "full_name": g.current_user.full_name,
                        "specialization": doctor.specialization,
                        "hospital_name": doctor.hospital_name,
                        "verification_status": doctor.verification_status,
                    },
                    "stats": {
                        "assigned_patients": 0,
                        "pending_reviews": 0,
                        "reviewed_cases": 0,
                        "upcoming_appointments": 0,
                        "disagreement_cases": 0,
                    },
                    "recent_activity": [],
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

    report_ids = _authorized_report_ids_for_doctor(doctor)
    reports = (
        MedicalReport.query.filter(MedicalReport.id.in_(report_ids)).order_by(MedicalReport.created_at.desc()).all()
        if report_ids
        else []
    )
    patient_ids = {r.patient_id for r in reports}
    appts = (
        Appointment.query.filter(
            Appointment.doctor_id == doctor.id,
            Appointment.status.in_(["requested", "confirmed"]),
            Appointment.appointment_date >= date.today(),
        )
        .order_by(Appointment.appointment_date.asc(), Appointment.appointment_time.asc())
        .all()
    )
    for a in appts:
        patient_ids.add(a.patient_id)

    pending_reviews = sum(1 for r in reports if r.review_status in ("pending_review", "under_review"))
    reviewed_cases = sum(1 for r in reports if r.review_status in ("reviewed", "further_evaluation_recommended"))
    disagreement_cases = sum(
        1 for r in reports if r.scan and r.scan.prediction and r.scan.prediction.model_agreement is False
    )

    return (
        jsonify(
            {
                "doctor": {
                    "id": doctor.id,
                    "doctor_code": doctor.doctor_code,
                    "full_name": g.current_user.full_name,
                    "qualification": doctor.qualification,
                    "specialization": doctor.specialization,
                    "hospital_name": doctor.hospital_name,
                    "verification_status": doctor.verification_status,
                },
                "stats": {
                    "assigned_patients": len(patient_ids),
                    "pending_reviews": pending_reviews,
                    "reviewed_cases": reviewed_cases,
                    "upcoming_appointments": len(appts),
                    "disagreement_cases": disagreement_cases,
                },
                "recent_activity": [_serialize_doctor_report_item(r) for r in reports[:5]],
                "upcoming_appointments": [
                    {
                        "id": a.id,
                        "appointment_code": a.appointment_code,
                        "patient_name": a.patient.user.full_name,
                        "patient_code": a.patient.patient_code,
                        "appointment_date": a.appointment_date.isoformat(),
                        "appointment_time": a.appointment_time,
                        "status": a.status,
                    }
                    for a in appts[:5]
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


@doctor_bp.route("/profile", methods=["GET"])
@require_role("doctor")
def get_doctor_profile():
    doctor = Doctor.query.filter_by(user_id=g.current_user.id).first()
    if not doctor:
        return jsonify({"error": "Doctor profile not found."}), 404
    return (
        jsonify(
            {
                "full_name": g.current_user.full_name,
                "email": g.current_user.email,
                "phone": g.current_user.phone,
                "doctor_code": doctor.doctor_code,
                "qualification": doctor.qualification,
                "specialization": doctor.specialization,
                "medical_registration_number": doctor.medical_registration_number,
                "hospital_name": doctor.hospital_name,
                "years_of_experience": doctor.years_of_experience,
                "verification_status": doctor.verification_status,
                "availability": doctor.get_availability(),
            }
        ),
        200,
    )


@doctor_bp.route("/profile", methods=["PATCH"])
@require_role("doctor")
def update_doctor_profile():
    doctor = Doctor.query.filter_by(user_id=g.current_user.id).first()
    if not doctor:
        return jsonify({"error": "Doctor profile not found."}), 404

    data = request.get_json(silent=True) or {}
    if "full_name" in data:
        name = sanitize_text(data.get("full_name"), 120)
        if len(name) < 2:
            return jsonify({"error": "Full name must be at least 2 characters."}), 400
        g.current_user.full_name = name
    if "phone" in data:
        phone = sanitize_text(data.get("phone"), 30)
        if not validate_phone(phone):
            return jsonify({"error": "Invalid phone number."}), 400
        g.current_user.phone = phone
    if "hospital_name" in data:
        hosp = sanitize_text(data.get("hospital_name"), 180)
        if len(hosp) >= 2:
            doctor.hospital_name = hosp
    if "availability" in data and isinstance(data["availability"], dict):
        days = [str(d)[:10] for d in data["availability"].get("days", []) if str(d).strip()]
        slots = [str(s)[:10] for s in data["availability"].get("slots", []) if str(s).strip()]
        doctor.availability_json = json.dumps({"days": days, "slots": slots})

    record_audit_log(g.current_user.id, "doctor_profile_updated", "doctor", doctor.doctor_code)
    db.session.commit()
    return jsonify({"message": "Doctor profile updated.", "availability": doctor.get_availability()}), 200


@doctor_bp.route("/patients", methods=["GET"])
@require_verified_doctor
def list_authorized_patients():
    doctor = g.current_doctor
    report_ids = _authorized_report_ids_for_doctor(doctor)
    reports = MedicalReport.query.filter(MedicalReport.id.in_(report_ids)).all() if report_ids else []
    patient_map = {}
    for r in reports:
        p = r.patient
        if p.id not in patient_map:
            patient_map[p.id] = {
                "patient_id": p.id,
                "patient_code": p.patient_code,
                "full_name": p.user.full_name,
                "date_of_birth": p.date_of_birth.isoformat() if p.date_of_birth else None,
                "gender": p.gender,
                "shared_reports_count": 0,
                "latest_report_id": r.id,
                "latest_report_date": r.created_at.isoformat() if r.created_at else None,
                "symptom_history": [
                    {
                        "id": s.id,
                        "selected_symptoms": json.loads(s.selected_symptoms),
                        "symptom_duration": s.symptom_duration,
                        "assessment_score": s.assessment_score,
                        "severity": s.severity,
                        "urgent_flag": s.urgent_flag,
                        "created_at": s.created_at.isoformat(),
                    }
                    for s in sorted(p.symptom_assessments, key=lambda x: x.created_at, reverse=True)[:5]
                ],
            }
        patient_map[p.id]["shared_reports_count"] += 1
        if r.created_at and patient_map[p.id]["latest_report_date"] < r.created_at.isoformat():
            patient_map[p.id]["latest_report_id"] = r.id
            patient_map[p.id]["latest_report_date"] = r.created_at.isoformat()

    return jsonify({"patients": list(patient_map.values())}), 200


@doctor_bp.route("/reports", methods=["GET"])
@require_verified_doctor
def list_doctor_reports():
    doctor = g.current_doctor
    report_ids = _authorized_report_ids_for_doctor(doctor)
    reports = (
        MedicalReport.query.filter(MedicalReport.id.in_(report_ids)).order_by(MedicalReport.created_at.desc()).all()
        if report_ids
        else []
    )
    return jsonify({"reports": [_serialize_doctor_report_item(r) for r in reports]}), 200


@doctor_bp.route("/pending-reviews", methods=["GET"])
@require_verified_doctor
def list_pending_reviews():
    doctor = g.current_doctor
    report_ids = _authorized_report_ids_for_doctor(doctor)
    reports = (
        MedicalReport.query.filter(
            MedicalReport.id.in_(report_ids),
            MedicalReport.review_status.in_(["pending_review", "under_review"]),
        )
        .order_by(MedicalReport.created_at.desc())
        .all()
        if report_ids
        else []
    )
    return jsonify({"reports": [_serialize_doctor_report_item(r) for r in reports]}), 200


@doctor_bp.route("/reports/<int:report_id>/review", methods=["POST"])
@require_verified_doctor
def review_report(report_id: int):
    doctor = g.current_doctor
    report = db.session.get(MedicalReport, report_id)
    if not report:
        return jsonify({"error": "Report not found."}), 404

    authorized_ids = _authorized_report_ids_for_doctor(doctor)
    if report.id not in authorized_ids:
        return jsonify({"error": "Forbidden: patient has not granted access to this report."}), 403

    data = request.get_json(silent=True) or {}
    review_status = sanitize_text(data.get("review_status"), 40) or "reviewed"
    if review_status not in ALLOWED_REVIEW_STATUSES:
        return jsonify({"error": "Invalid review_status value."}), 400

    clinical_observations = sanitize_text(data.get("clinical_observations"), 3000)
    doctor_interpretation = sanitize_text(data.get("doctor_interpretation"), 3000)
    additional_recommendations = sanitize_text(data.get("additional_recommendations"), 2000)
    doctor_notes = sanitize_text(data.get("doctor_notes"), 2000)
    follow_up_raw = sanitize_text(data.get("follow_up_date"), 20)

    follow_up_date = None
    if follow_up_raw:
        try:
            follow_up_date = date.fromisoformat(follow_up_raw)
        except ValueError:
            return jsonify({"error": "Invalid follow_up_date format (YYYY-MM-DD)."}), 400

    now = utcnow()
    history = json.loads(report.revision_history or "[]")
    history.append(
        {
            "doctor_id": doctor.id,
            "doctor_code": doctor.doctor_code,
            "doctor_name": g.current_user.full_name,
            "review_status": review_status,
            "clinical_observations": clinical_observations,
            "doctor_interpretation": doctor_interpretation,
            "additional_recommendations": additional_recommendations,
            "follow_up_date": follow_up_date.isoformat() if follow_up_date else None,
            "timestamp": now.isoformat(),
        }
    )

    report.doctor_id = doctor.id
    report.clinical_observations = clinical_observations or report.clinical_observations
    report.doctor_interpretation = doctor_interpretation or report.doctor_interpretation
    report.additional_recommendations = additional_recommendations
    report.doctor_notes = doctor_notes
    report.follow_up_date = follow_up_date
    report.review_status = review_status
    report.reviewed_at = now
    report.revision_history = json.dumps(history)

    db.session.add(
        Notification(
            user_id=report.patient.user_id,
            message=(
                f"Dr. {g.current_user.full_name} updated clinical review for report {report.report_code} "
                f"(status: {review_status.replace('_', ' ')})."
            ),
            notification_type="clinical_review",
        )
    )
    record_audit_log(g.current_user.id, "report_reviewed", "medical_report", report.report_code)
    db.session.commit()

    return jsonify({"message": "Clinical review saved.", "report": _serialize_doctor_report_item(report)}), 200
