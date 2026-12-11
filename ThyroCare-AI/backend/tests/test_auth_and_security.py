"""
Tests for registration, Argon2id hashing, secure cookie sessions, CSRF protection,
login rate limiting, logout, and password reset flows.
"""
from __future__ import annotations

from app.models import User
from app.utils.security import verify_password


def _patient_payload(email: str = "alice@example.com"):
    return {
        "full_name": "Alice Patient",
        "email": email,
        "phone": "+1 555-010-2000",
        "date_of_birth": "1992-05-14",
        "gender": "Female",
        "password": "StrongPass!123",
        "confirm_password": "StrongPass!123",
        "consent": True,
    }


def _doctor_payload(email: str = "dr.bob@example.com", reg_no: str = "MED-REG-9001"):
    return {
        "full_name": "Bob Clinician",
        "email": email,
        "phone": "+1 555-019-8888",
        "qualification": "MD Endocrinology",
        "specialization": "Endocrinology",
        "medical_registration_number": reg_no,
        "hospital_name": "City Thyroid Center",
        "years_of_experience": 9,
        "password": "DoctorPass!123",
        "confirm_password": "DoctorPass!123",
        "consent": True,
    }


def test_patient_registration_and_argon2_hash(app, client):
    resp = client.post("/api/v1/auth/register/patient", json=_patient_payload())
    assert resp.status_code == 201
    data = resp.get_json()
    assert data["patient_code"].startswith("TC-PAT-")
    assert data["user"]["role"] == "patient"

    with app.app_context():
        u = User.query.filter_by(email="alice@example.com").first()
        assert u is not None
        assert u.password_hash.startswith("$argon2id$")
        assert verify_password(u.password_hash, "StrongPass!123")

    # Duplicate email returns 409
    dup = client.post("/api/v1/auth/register/patient", json=_patient_payload())
    assert dup.status_code == 409


def test_doctor_registration_defaults_pending(client):
    resp = client.post("/api/v1/auth/register/doctor", json=_doctor_payload())
    assert resp.status_code == 201
    data = resp.get_json()
    assert data["doctor_code"].startswith("TC-DOC-")
    assert data["verification_status"] == "pending"


def test_cookie_auth_csrf_and_logout(client):
    client.post("/api/v1/auth/register/patient", json=_patient_payload())

    login_resp = client.post(
        "/api/v1/auth/login",
        json={"email": "alice@example.com", "password": "StrongPass!123", "remember_me": False},
    )
    assert login_resp.status_code == 200
    login_data = login_resp.get_json()
    csrf_token = login_data["user"]["csrf_token"]
    assert csrf_token
    set_cookie_hdr = login_resp.headers.get("Set-Cookie", "")
    assert "thyrocare_session=" in set_cookie_hdr
    assert "HttpOnly" in set_cookie_hdr

    # /auth/me succeeds with cookie
    me_resp = client.get("/api/v1/auth/me")
    assert me_resp.status_code == 200
    assert me_resp.get_json()["authenticated"] is True

    # Mutating endpoint without CSRF fails 403
    no_csrf = client.patch("/api/v1/patient/profile", json={"full_name": "Alice Updated"})
    assert no_csrf.status_code == 403

    # Mutating endpoint with CSRF succeeds 200
    with_csrf = client.patch(
        "/api/v1/patient/profile",
        json={"full_name": "Alice Updated"},
        headers={"X-CSRF-Token": csrf_token},
    )
    assert with_csrf.status_code == 200

    # Logout with CSRF revokes session
    out_resp = client.post("/api/v1/auth/logout", headers={"X-CSRF-Token": csrf_token})
    assert out_resp.status_code == 200
    assert client.get("/api/v1/auth/me").status_code == 401


def test_login_rate_limiting_and_password_reset(client):
    client.post("/api/v1/auth/register/patient", json=_patient_payload("rate@example.com"))

    for _ in range(5):
        r = client.post("/api/v1/auth/login", json={"email": "rate@example.com", "password": "WrongPassword!1"})
        assert r.status_code == 401

    blocked = client.post("/api/v1/auth/login", json={"email": "rate@example.com", "password": "StrongPass!123"})
    assert blocked.status_code == 429

    # Forgot & reset password
    forgot = client.post("/api/v1/auth/forgot-password", json={"email": "rate@example.com"})
    assert forgot.status_code == 200
    token = forgot.get_json()["dev_reset_token"]
    assert token

    reset = client.post(
        "/api/v1/auth/reset-password",
        json={
            "token": token,
            "new_password": "NewStrongPass!456",
            "confirm_password": "NewStrongPass!456",
        },
    )
    assert reset.status_code == 200

    # Re-using reset token fails
    reuse = client.post(
        "/api/v1/auth/reset-password",
        json={
            "token": token,
            "new_password": "NewStrongPass!456",
            "confirm_password": "NewStrongPass!456",
        },
    )
    assert reuse.status_code == 400
