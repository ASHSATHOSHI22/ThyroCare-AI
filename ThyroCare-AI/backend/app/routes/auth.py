"""
Authentication, registration, session management, password reset,
and prototype administrator doctor-verification routes.
"""
from __future__ import annotations

import secrets
from datetime import date, datetime, timedelta, timezone

from flask import Blueprint, current_app, g, jsonify, make_response, request
from sqlalchemy.exc import IntegrityError

from app.extensions import db
from app.models import (
    Doctor,
    Notification,
    PasswordResetToken,
    Patient,
    User,
    UserSession,
)
from app.utils.security import (
    check_login_rate_limit,
    clear_auth_cookie,
    clear_login_attempts,
    create_server_session,
    ensure_aware,
    generate_opaque_token,
    hash_password,
    hash_token,
    load_authenticated_session,
    record_audit_log,
    record_failed_login,
    require_auth,
    revoke_all_user_sessions,
    sanitize_text,
    set_auth_cookie,
    utcnow,
    validate_email,
    validate_password_strength,
    validate_phone,
    verify_csrf_for_session,
    verify_password,
)

auth_bp = Blueprint("auth", __name__, url_prefix="/api/v1")


def _generate_unique_code(prefix: str) -> str:
    return f"{prefix}-{secrets.token_hex(3).upper()}"


def _serialize_user_payload(user: User, csrf_token: str | None = None) -> dict:
    payload = {
        "id": user.id,
        "full_name": user.full_name,
        "email": user.email,
        "phone": user.phone,
        "role": user.role,
        "is_active": user.is_active,
        "created_at": user.created_at.isoformat() if user.created_at else None,
        "last_login": user.last_login.isoformat() if user.last_login else None,
    }
    if csrf_token is not None:
        payload["csrf_token"] = csrf_token
    if user.role == "patient" and user.patient_profile:
        p = user.patient_profile
        payload["patient"] = {
            "id": p.id,
            "patient_code": p.patient_code,
            "date_of_birth": p.date_of_birth.isoformat() if p.date_of_birth else None,
            "gender": p.gender,
        }
    elif user.role == "doctor" and user.doctor_profile:
        d = user.doctor_profile
        payload["doctor"] = {
            "id": d.id,
            "doctor_code": d.doctor_code,
            "qualification": d.qualification,
            "specialization": d.specialization,
            "medical_registration_number": d.medical_registration_number,
            "hospital_name": d.hospital_name,
            "years_of_experience": d.years_of_experience,
            "verification_status": d.verification_status,
            "availability": d.get_availability(),
        }
    return payload


@auth_bp.route("/auth/register/patient", methods=["POST"])
def register_patient():
    data = request.get_json(silent=True) or {}

    full_name = sanitize_text(data.get("full_name"), 120)
    email = sanitize_text(data.get("email"), 255).lower()
    phone = sanitize_text(data.get("phone"), 30)
    dob_str = sanitize_text(data.get("date_of_birth"), 20)
    gender = sanitize_text(data.get("gender"), 32) or None
    password = data.get("password") or ""
    confirm_password = data.get("confirm_password") or ""
    consent = bool(data.get("consent"))

    errors = {}
    if len(full_name) < 2:
        errors["full_name"] = "Full name must be at least 2 characters."
    if not validate_email(email):
        errors["email"] = "Please provide a valid email address."
    if not validate_phone(phone):
        errors["phone"] = "Please provide a valid mobile number."

    dob = None
    if not dob_str:
        errors["date_of_birth"] = "Date of birth is required."
    else:
        try:
            dob = date.fromisoformat(dob_str)
            if dob >= date.today():
                errors["date_of_birth"] = "Date of birth must be in the past."
        except ValueError:
            errors["date_of_birth"] = "Invalid date format (expected YYYY-MM-DD)."

    pw_err = validate_password_strength(password)
    if pw_err:
        errors["password"] = pw_err
    if password != confirm_password:
        errors["confirm_password"] = "Passwords do not match."
    if not consent:
        errors["consent"] = "You must accept the Terms of Service and Privacy Notice."

    if errors:
        return jsonify({"error": "Validation failed.", "fields": errors}), 400

    if User.query.filter_by(email=email).first():
        return jsonify({"error": "An account with this email address already exists."}), 409

    try:
        user = User(
            full_name=full_name,
            email=email,
            phone=phone,
            password_hash=hash_password(password),
            role="patient",
            is_active=True,
        )
        db.session.add(user)
        db.session.flush()

        patient_code = _generate_unique_code("TC-PAT")
        while Patient.query.filter_by(patient_code=patient_code).first():
            patient_code = _generate_unique_code("TC-PAT")

        patient = Patient(
            user_id=user.id,
            patient_code=patient_code,
            date_of_birth=dob,
            gender=gender,
        )
        db.session.add(patient)
        db.session.add(
            Notification(
                user_id=user.id,
                message=f"Welcome to ThyroCare AI! Your Patient ID is {patient_code}.",
                notification_type="welcome",
            )
        )
        record_audit_log(user.id, "patient_registered", "user", user.id)
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        return jsonify({"error": "Account already exists or unique constraint failed."}), 409
    except Exception:
        db.session.rollback()
        return jsonify({"error": "Failed to complete patient registration."}), 500

    return (
        jsonify(
            {
                "message": "Patient registration successful.",
                "patient_code": patient.patient_code,
                "user": _serialize_user_payload(user),
            }
        ),
        201,
    )


@auth_bp.route("/auth/register/doctor", methods=["POST"])
def register_doctor():
    data = request.get_json(silent=True) or {}

    full_name = sanitize_text(data.get("full_name"), 120)
    email = sanitize_text(data.get("email"), 255).lower()
    phone = sanitize_text(data.get("phone"), 30)
    qualification = sanitize_text(data.get("qualification"), 150)
    specialization = sanitize_text(data.get("specialization"), 120)
    med_reg = sanitize_text(data.get("medical_registration_number"), 80)
    hospital_name = sanitize_text(data.get("hospital_name"), 180)
    years_raw = data.get("years_of_experience")
    password = data.get("password") or ""
    confirm_password = data.get("confirm_password") or ""
    consent = bool(data.get("consent"))

    errors = {}
    if len(full_name) < 2:
        errors["full_name"] = "Full name is required."
    if not validate_email(email):
        errors["email"] = "Please provide a valid email address."
    if not validate_phone(phone):
        errors["phone"] = "Please provide a valid mobile number."
    if len(qualification) < 2:
        errors["qualification"] = "Medical qualification is required."
    if len(specialization) < 2:
        errors["specialization"] = "Specialization is required."
    if len(med_reg) < 3:
        errors["medical_registration_number"] = "Medical registration number is required."
    if len(hospital_name) < 2:
        errors["hospital_name"] = "Hospital or clinic name is required."

    try:
        years = int(years_raw)
        if years < 0 or years > 70:
            errors["years_of_experience"] = "Years of experience must be between 0 and 70."
    except (TypeError, ValueError):
        years = 0
        errors["years_of_experience"] = "Years of experience must be a valid integer."

    pw_err = validate_password_strength(password)
    if pw_err:
        errors["password"] = pw_err
    if password != confirm_password:
        errors["confirm_password"] = "Passwords do not match."
    if not consent:
        errors["consent"] = "You must accept the Terms of Service and Prototype Verification Policy."

    if errors:
        return jsonify({"error": "Validation failed.", "fields": errors}), 400

    if User.query.filter_by(email=email).first():
        return jsonify({"error": "An account with this email address already exists."}), 409
    if Doctor.query.filter_by(medical_registration_number=med_reg).first():
        return jsonify({"error": "This medical registration number is already registered."}), 409

    try:
        user = User(
            full_name=full_name,
            email=email,
            phone=phone,
            password_hash=hash_password(password),
            role="doctor",
            is_active=True,
        )
        db.session.add(user)
        db.session.flush()

        doctor_code = _generate_unique_code("TC-DOC")
        while Doctor.query.filter_by(doctor_code=doctor_code).first():
            doctor_code = _generate_unique_code("TC-DOC")

        doctor = Doctor(
            user_id=user.id,
            doctor_code=doctor_code,
            qualification=qualification,
            specialization=specialization,
            medical_registration_number=med_reg,
            hospital_name=hospital_name,
            years_of_experience=years,
            verification_status="pending",
        )
        db.session.add(doctor)
        db.session.add(
            Notification(
                user_id=user.id,
                message=(
                    f"Doctor account registered ({doctor_code}). "
                    "Status is 'pending' administrator verification (academic prototype workflow)."
                ),
                notification_type="verification",
            )
        )
        record_audit_log(user.id, "doctor_registered_pending", "doctor", doctor.doctor_code)
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        return jsonify({"error": "Account or registration number already exists."}), 409
    except Exception:
        db.session.rollback()
        return jsonify({"error": "Failed to complete doctor registration."}), 500

    return (
        jsonify(
            {
                "message": (
                    "Doctor registration submitted. Your account is pending administrator "
                    "verification before clinical record access is permitted."
                ),
                "doctor_code": doctor.doctor_code,
                "verification_status": doctor.verification_status,
                "user": _serialize_user_payload(user),
            }
        ),
        201,
    )


@auth_bp.route("/auth/login", methods=["POST"])
def login():
    data = request.get_json(silent=True) or {}
    email = sanitize_text(data.get("email"), 255).lower()
    password = data.get("password") or ""
    remember_me = bool(data.get("remember_me", False))

    if not email or not password:
        return jsonify({"error": "Email and password are required."}), 400

    rate_key = f"{request.remote_addr or 'local'}:{email}"
    allowed, retry_after = check_login_rate_limit(rate_key)
    if not allowed:
        return (
            jsonify(
                {
                    "error": f"Too many login attempts. Please wait {retry_after} seconds before trying again.",
                    "retry_after": retry_after,
                }
            ),
            429,
        )

    user = User.query.filter_by(email=email).first()
    if not user or not user.is_active or not verify_password(user.password_hash, password):
        record_failed_login(rate_key)
        record_audit_log(user.id if user else None, "login_failed", "auth", email)
        db.session.commit()
        return jsonify({"error": "Invalid email or password."}), 401

    clear_login_attempts(rate_key)

    # Rotate any existing session token in this browser if present
    old_raw = request.cookies.get(current_app.config["SESSION_COOKIE_NAME"])
    if old_raw:
        old_sess = UserSession.query.filter_by(session_token_hash=hash_token(old_raw)).first()
        if old_sess and old_sess.revoked_at is None:
            old_sess.revoked_at = utcnow()

    user.last_login = utcnow()
    raw_token, session_obj = create_server_session(user, remember_me=remember_me)
    record_audit_log(user.id, "login_success", "session", session_obj.id)
    db.session.commit()

    # Role is strictly derived from server-side DB user.role
    resp = make_response(
        jsonify(
            {
                "message": "Login successful.",
                "user": _serialize_user_payload(user, csrf_token=session_obj.csrf_token),
            }
        ),
        200,
    )
    set_auth_cookie(resp, raw_token, remember_me=remember_me)
    return resp


@auth_bp.route("/auth/logout", methods=["POST"])
def logout():
    user, session_obj = load_authenticated_session()
    if session_obj:
        if not verify_csrf_for_session(session_obj):
            return jsonify({"error": "Invalid or missing CSRF token."}), 403
        session_obj.revoked_at = utcnow()
        if user:
            record_audit_log(user.id, "logout", "session", session_obj.id)
        db.session.commit()

    resp = make_response(jsonify({"message": "Logged out successfully."}), 200)
    clear_auth_cookie(resp)
    return resp


@auth_bp.route("/auth/me", methods=["GET"])
def current_session():
    user, session_obj = load_authenticated_session()
    if not user or not session_obj:
        return jsonify({"authenticated": False, "user": None}), 401
    return (
        jsonify(
            {
                "authenticated": True,
                "user": _serialize_user_payload(user, csrf_token=session_obj.csrf_token),
            }
        ),
        200,
    )


@auth_bp.route("/auth/forgot-password", methods=["POST"])
def forgot_password():
    data = request.get_json(silent=True) or {}
    email = sanitize_text(data.get("email"), 255).lower()
    if not validate_email(email):
        return jsonify({"error": "Please enter a valid email address."}), 400

    user = User.query.filter_by(email=email).first()
    email_configured = bool(current_app.config.get("SMTP_HOST"))

    dev_token = None
    if user and user.is_active:
        # Invalidate previous unused tokens for this user
        PasswordResetToken.query.filter(
            PasswordResetToken.user_id == user.id,
            PasswordResetToken.used_at.is_(None),
        ).update({"used_at": utcnow()}, synchronize_session=False)

        raw_reset = generate_opaque_token(32)
        ttl = current_app.config.get("PASSWORD_RESET_EXPIRATION", 1800)
        token_row = PasswordResetToken(
            user_id=user.id,
            token_hash=hash_token(raw_reset),
            expires_at=utcnow() + timedelta(seconds=ttl),
        )
        db.session.add(token_row)
        record_audit_log(user.id, "password_reset_requested", "user", user.id)
        db.session.commit()
        if current_app.config.get("APP_ENV") in ("development", "testing") and not email_configured:
            dev_token = raw_reset

    response_body = {
        "email_configured": email_configured,
        "message": (
            "Email delivery is not configured in this local academic environment. "
            "A single-use expiring reset token has been generated on the server for verified local testing."
            if not email_configured
            else "If an account exists for that email, reset instructions have been dispatched."
        ),
    }
    if dev_token is not None:
        response_body["dev_reset_token"] = dev_token
    return jsonify(response_body), 200


@auth_bp.route("/auth/reset-password", methods=["POST"])
def reset_password():
    data = request.get_json(silent=True) or {}
    raw_token = sanitize_text(data.get("token"), 256)
    new_password = data.get("new_password") or ""
    confirm_password = data.get("confirm_password") or ""

    if not raw_token:
        return jsonify({"error": "Reset token is required."}), 400
    pw_err = validate_password_strength(new_password)
    if pw_err:
        return jsonify({"error": pw_err}), 400
    if new_password != confirm_password:
        return jsonify({"error": "Passwords do not match."}), 400

    token_row = PasswordResetToken.query.filter_by(token_hash=hash_token(raw_token)).first()
    if not token_row or token_row.used_at is not None:
        return jsonify({"error": "Invalid or already used password reset token."}), 400
    if ensure_aware(token_row.expires_at) <= utcnow():
        return jsonify({"error": "Password reset token has expired."}), 400

    user = db.session.get(User, token_row.user_id)
    if not user or not user.is_active:
        return jsonify({"error": "Account unavailable."}), 400

    user.password_hash = hash_password(new_password)
    token_row.used_at = utcnow()
    revoke_all_user_sessions(user.id)
    record_audit_log(user.id, "password_reset_completed", "user", user.id)
    db.session.commit()

    resp = make_response(jsonify({"message": "Password has been reset. Please log in with your new password."}), 200)
    clear_auth_cookie(resp)
    return resp


@auth_bp.route("/auth/change-password", methods=["POST"])
@require_auth
def change_password():
    data = request.get_json(silent=True) or {}
    current_password = data.get("current_password") or ""
    new_password = data.get("new_password") or ""
    confirm_password = data.get("confirm_password") or ""

    user = g.current_user
    if not verify_password(user.password_hash, current_password):
        return jsonify({"error": "Current password is incorrect."}), 401
    pw_err = validate_password_strength(new_password)
    if pw_err:
        return jsonify({"error": pw_err}), 400
    if new_password != confirm_password:
        return jsonify({"error": "New passwords do not match."}), 400

    user.password_hash = hash_password(new_password)
    revoke_all_user_sessions(user.id)
    raw_token, new_sess = create_server_session(user, remember_me=g.current_session.remember_me)
    record_audit_log(user.id, "password_changed", "user", user.id)
    db.session.commit()

    resp = make_response(
        jsonify(
            {
                "message": "Password updated successfully.",
                "csrf_token": new_sess.csrf_token,
            }
        ),
        200,
    )
    set_auth_cookie(resp, raw_token, remember_me=new_sess.remember_me)
    return resp


@auth_bp.route("/admin/doctors", methods=["GET"])
def admin_list_doctors():
    """Academic prototype admin endpoint to view pending/verified/rejected doctor accounts."""
    admin_key = current_app.config.get("ADMIN_VERIFICATION_KEY")
    user, _ = load_authenticated_session()
    is_admin_user = bool(user and user.role == "admin")
    has_key = bool(admin_key and secrets.compare_digest(request.headers.get("X-Admin-Verification-Key", ""), admin_key))

    if not (is_admin_user or has_key):
        return jsonify({"error": "Administrator authorization required."}), 403

    doctors = Doctor.query.order_by(Doctor.created_at.desc()).all()
    return (
        jsonify(
            {
                "prototype_notice": (
                    "Academic prototype verification workflow: administrator approval grants portal access "
                    "and does not replace real medical licensing board credential verification."
                ),
                "doctors": [
                    {
                        "id": d.id,
                        "doctor_code": d.doctor_code,
                        "full_name": d.user.full_name,
                        "email": d.user.email,
                        "qualification": d.qualification,
                        "specialization": d.specialization,
                        "medical_registration_number": d.medical_registration_number,
                        "hospital_name": d.hospital_name,
                        "years_of_experience": d.years_of_experience,
                        "verification_status": d.verification_status,
                        "created_at": d.created_at.isoformat() if d.created_at else None,
                    }
                    for d in doctors
                ],
            }
        ),
        200,
    )


@auth_bp.route("/admin/doctors/<int:doctor_id>/verify", methods=["POST"])
def admin_verify_doctor(doctor_id: int):
    """Approve or reject a doctor account in the academic prototype admin workflow."""
    admin_key = current_app.config.get("ADMIN_VERIFICATION_KEY")
    user, session_obj = load_authenticated_session()
    is_admin_user = bool(user and user.role == "admin" and verify_csrf_for_session(session_obj))
    has_key = bool(admin_key and secrets.compare_digest(request.headers.get("X-Admin-Verification-Key", ""), admin_key))

    if not (is_admin_user or has_key):
        return jsonify({"error": "Administrator authorization required."}), 403

    data = request.get_json(silent=True) or {}
    new_status = sanitize_text(data.get("verification_status"), 20).lower()
    if new_status not in ("verified", "rejected", "pending"):
        return jsonify({"error": "verification_status must be 'verified', 'rejected', or 'pending'."}), 400

    doctor = db.session.get(Doctor, doctor_id)
    if not doctor:
        return jsonify({"error": "Doctor not found."}), 404

    doctor.verification_status = new_status
    db.session.add(
        Notification(
            user_id=doctor.user_id,
            message=f"Your doctor verification status was updated to '{new_status}' by prototype administrator.",
            notification_type="verification",
        )
    )
    record_audit_log(
        user.id if user else None,
        f"doctor_verification_{new_status}",
        "doctor",
        doctor.doctor_code,
    )
    db.session.commit()

    return (
        jsonify(
            {
                "message": f"Doctor {doctor.doctor_code} status updated to {new_status}.",
                "doctor_id": doctor.id,
                "verification_status": doctor.verification_status,
            }
        ),
        200,
    )
