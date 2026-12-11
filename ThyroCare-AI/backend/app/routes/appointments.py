"""
Verified doctor directory, availability slots, and appointment booking/management routes.
Prevents double-booking and never exposes unverified doctors or fabricated practitioners.
"""
from __future__ import annotations

import secrets
from datetime import date

from flask import Blueprint, g, jsonify, request

from app.extensions import db
from app.models import Appointment, Doctor, MedicalReport, Notification, Patient, RecordAccessPermission
from app.utils.security import record_audit_log, require_auth, require_role, sanitize_text, utcnow

appointments_bp = Blueprint("appointments", __name__, url_prefix="/api/v1")

ACTIVE_APPT_STATUSES = ("requested", "confirmed")


def _serialize_appointment(a: Appointment) -> dict:
    return {
        "id": a.id,
        "appointment_code": a.appointment_code,
        "patient_id": a.patient_id,
        "patient_name": a.patient.user.full_name,
        "patient_code": a.patient.patient_code,
        "doctor_id": a.doctor_id,
        "doctor_name": a.doctor.user.full_name,
        "doctor_code": a.doctor.doctor_code,
        "specialization": a.doctor.specialization,
        "hospital_name": a.doctor.hospital_name,
        "appointment_date": a.appointment_date.isoformat(),
        "appointment_time": a.appointment_time,
        "reason": a.reason,
        "status": a.status,
        "doctor_response_note": a.doctor_response_note,
        "created_at": a.created_at.isoformat() if a.created_at else None,
    }


@appointments_bp.route("/doctors", methods=["GET"])
@require_auth
def list_verified_doctors():
    search = sanitize_text(request.args.get("search"), 100).lower()
    specialization = sanitize_text(request.args.get("specialization"), 100).lower()

    doctors = Doctor.query.filter_by(verification_status="verified").all()
    results = []
    for d in doctors:
        name_l = d.user.full_name.lower()
        spec_l = d.specialization.lower()
        hosp_l = d.hospital_name.lower()
        if search and (search not in name_l and search not in hosp_l and search not in spec_l):
            continue
        if specialization and specialization != "all" and specialization not in spec_l:
            continue
        results.append(
            {
                "id": d.id,
                "doctor_code": d.doctor_code,
                "full_name": d.user.full_name,
                "qualification": d.qualification,
                "specialization": d.specialization,
                "hospital_name": d.hospital_name,
                "years_of_experience": d.years_of_experience,
                "verification_status": d.verification_status,
                "availability": d.get_availability(),
            }
        )
    return jsonify({"doctors": results}), 200


@appointments_bp.route("/doctors/<int:doctor_id>/availability", methods=["GET"])
@require_auth
def get_doctor_availability(doctor_id: int):
    doctor = db.session.get(Doctor, doctor_id)
    if not doctor or doctor.verification_status != "verified":
        return jsonify({"error": "Verified doctor not found."}), 404

    date_str = sanitize_text(request.args.get("date"), 20)
    avail = doctor.get_availability()
    booked_slots = []
    if date_str:
        try:
            target_date = date.fromisoformat(date_str)
            booked = Appointment.query.filter(
                Appointment.doctor_id == doctor.id,
                Appointment.appointment_date == target_date,
                Appointment.status.in_(ACTIVE_APPT_STATUSES),
            ).all()
            booked_slots = [b.appointment_time for b in booked]
        except ValueError:
            return jsonify({"error": "Invalid date format (YYYY-MM-DD)."}), 400

    all_slots = avail.get("slots", [])
    return (
        jsonify(
            {
                "doctor_id": doctor.id,
                "days": avail.get("days", []),
                "slots": [
                    {"time": s, "available": s not in booked_slots}
                    for s in all_slots
                ],
                "booked_slots": booked_slots,
            }
        ),
        200,
    )


@appointments_bp.route("/appointments", methods=["POST"])
@require_role("patient")
def request_appointment():
    patient = Patient.query.filter_by(user_id=g.current_user.id).first()
    if not patient:
        return jsonify({"error": "Patient profile not found."}), 404

    data = request.get_json(silent=True) or {}
    doctor_id = data.get("doctor_id")
    date_str = sanitize_text(data.get("appointment_date"), 20)
    time_str = sanitize_text(data.get("appointment_time"), 20)
    reason = sanitize_text(data.get("reason"), 1000)
    share_report_id = data.get("report_id")

    if not doctor_id or not date_str or not time_str or len(reason) < 3:
        return jsonify({"error": "doctor_id, appointment_date, appointment_time, and reason are required."}), 400

    doctor = db.session.get(Doctor, int(doctor_id))
    if not doctor or doctor.verification_status != "verified":
        return jsonify({"error": "Appointments can only be requested with verified doctors."}), 400

    try:
        appt_date = date.fromisoformat(date_str)
        if appt_date < date.today():
            return jsonify({"error": "Appointment date cannot be in the past."}), 400
    except ValueError:
        return jsonify({"error": "Invalid appointment_date (expected YYYY-MM-DD)."}), 400

    avail = doctor.get_availability()
    allowed_slots = avail.get("slots", [])
    if allowed_slots and time_str not in allowed_slots:
        return jsonify({"error": "Selected time slot is not in doctor's configured availability."}), 400

    # Prevent double-booking
    conflict = Appointment.query.filter(
        Appointment.doctor_id == doctor.id,
        Appointment.appointment_date == appt_date,
        Appointment.appointment_time == time_str,
        Appointment.status.in_(ACTIVE_APPT_STATUSES),
    ).first()
    if conflict:
        return jsonify({"error": "This appointment slot is already booked. Please choose another time."}), 409

    appt_code = f"APT-{secrets.token_hex(3).upper()}"
    appt = Appointment(
        appointment_code=appt_code,
        patient_id=patient.id,
        doctor_id=doctor.id,
        appointment_date=appt_date,
        appointment_time=time_str,
        reason=reason,
        status="requested",
    )
    db.session.add(appt)

    # Optionally share report at booking time
    if share_report_id:
        report = db.session.get(MedicalReport, int(share_report_id))
        if report and report.patient_id == patient.id:
            existing_perm = RecordAccessPermission.query.filter_by(
                patient_id=patient.id,
                doctor_id=doctor.id,
                report_id=report.id,
                revoked_at=None,
            ).first()
            if not existing_perm:
                db.session.add(
                    RecordAccessPermission(
                        patient_id=patient.id,
                        doctor_id=doctor.id,
                        report_id=report.id,
                        granted_at=utcnow(),
                    )
                )
            if report.doctor_id is None:
                report.doctor_id = doctor.id

    db.session.add(
        Notification(
            user_id=doctor.user_id,
            message=f"New appointment request ({appt_code}) from {g.current_user.full_name} for {appt_date.isoformat()} at {time_str}.",
            notification_type="appointment",
        )
    )
    record_audit_log(g.current_user.id, "appointment_requested", "appointment", appt_code)
    db.session.commit()

    return jsonify({"message": "Appointment requested.", "appointment": _serialize_appointment(appt)}), 201


@appointments_bp.route("/appointments", methods=["GET"])
@require_auth
def list_appointments():
    user = g.current_user
    if user.role == "patient":
        patient = Patient.query.filter_by(user_id=user.id).first()
        if not patient:
            return jsonify({"appointments": []}), 200
        appts = (
            Appointment.query.filter_by(patient_id=patient.id)
            .order_by(Appointment.appointment_date.desc(), Appointment.appointment_time.desc())
            .all()
        )
    elif user.role == "doctor":
        doctor = Doctor.query.filter_by(user_id=user.id).first()
        if not doctor or doctor.verification_status != "verified":
            return jsonify({"error": "Only verified doctors can view clinical appointments."}), 403
        appts = (
            Appointment.query.filter_by(doctor_id=doctor.id)
            .order_by(Appointment.appointment_date.desc(), Appointment.appointment_time.desc())
            .all()
        )
    else:
        return jsonify({"appointments": []}), 200

    return jsonify({"appointments": [_serialize_appointment(a) for a in appts]}), 200


@appointments_bp.route("/appointments/<int:appointment_id>", methods=["PATCH"])
@require_auth
def update_appointment(appointment_id: int):
    appt = db.session.get(Appointment, appointment_id)
    if not appt:
        return jsonify({"error": "Appointment not found."}), 404

    data = request.get_json(silent=True) or {}
    new_status = sanitize_text(data.get("status"), 20).lower()
    note = sanitize_text(data.get("doctor_response_note"), 500)
    new_date_str = sanitize_text(data.get("appointment_date"), 20)
    new_time_str = sanitize_text(data.get("appointment_time"), 20)

    user = g.current_user
    if user.role == "patient":
        patient = Patient.query.filter_by(user_id=user.id).first()
        if not patient or appt.patient_id != patient.id:
            return jsonify({"error": "Forbidden."}), 403
        if new_status != "cancelled":
            return jsonify({"error": "Patients may only cancel their own appointments."}), 400
        appt.status = "cancelled"
        db.session.add(
            Notification(
                user_id=appt.doctor.user_id,
                message=f"Appointment {appt.appointment_code} was cancelled by patient {user.full_name}.",
                notification_type="appointment",
            )
        )
    elif user.role == "doctor":
        doctor = Doctor.query.filter_by(user_id=user.id).first()
        if not doctor or doctor.verification_status != "verified" or appt.doctor_id != doctor.id:
            return jsonify({"error": "Forbidden."}), 403

        if new_date_str or new_time_str:
            try:
                target_date = date.fromisoformat(new_date_str) if new_date_str else appt.appointment_date
            except ValueError:
                return jsonify({"error": "Invalid appointment_date format."}), 400
            target_time = new_time_str or appt.appointment_time
            conflict = Appointment.query.filter(
                Appointment.doctor_id == doctor.id,
                Appointment.id != appt.id,
                Appointment.appointment_date == target_date,
                Appointment.appointment_time == target_time,
                Appointment.status.in_(ACTIVE_APPT_STATUSES),
            ).first()
            if conflict:
                return jsonify({"error": "Target reschedule slot is already booked."}), 409
            appt.appointment_date = target_date
            appt.appointment_time = target_time

        if new_status:
            if new_status not in ("requested", "confirmed", "completed", "cancelled", "rejected"):
                return jsonify({"error": "Invalid appointment status."}), 400
            appt.status = new_status
        if note:
            appt.doctor_response_note = note

        db.session.add(
            Notification(
                user_id=appt.patient.user_id,
                message=f"Dr. {user.full_name} updated appointment {appt.appointment_code} to '{appt.status}'.",
                notification_type="appointment",
            )
        )
    else:
        return jsonify({"error": "Forbidden."}), 403

    record_audit_log(user.id, f"appointment_{appt.status}", "appointment", appt.appointment_code)
    db.session.commit()
    return jsonify({"message": "Appointment updated.", "appointment": _serialize_appointment(appt)}), 200
