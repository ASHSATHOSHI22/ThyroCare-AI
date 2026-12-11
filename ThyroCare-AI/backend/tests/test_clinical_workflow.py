"""
End-to-end clinical workflow tests: RBAC for unverified vs verified doctors,
scan upload & analysis, image access control, report sharing/revocation,
clinical review, PDF export, appointments, and symptom checker.
"""
from __future__ import annotations

import io
from datetime import date, timedelta

from tests.conftest import get_sample_tn5000_image, make_png_bytes


def _register_and_login_patient(client, email="pat1@example.com"):
    reg = client.post(
        "/api/v1/auth/register/patient",
        json={
            "full_name": "Maya Patient",
            "email": email,
            "phone": "+1 555-222-3333",
            "date_of_birth": "1988-03-10",
            "gender": "Female",
            "password": "PatientPass!123",
            "confirm_password": "PatientPass!123",
            "consent": True,
        },
    )
    assert reg.status_code == 201
    login = client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": "PatientPass!123"},
    )
    assert login.status_code == 200
    return login.get_json()["user"]


def _register_doctor(client, email="doc1@example.com", reg_no="REG-1001"):
    reg = client.post(
        "/api/v1/auth/register/doctor",
        json={
            "full_name": "Arjun Specialist",
            "email": email,
            "phone": "+1 555-444-5555",
            "qualification": "MD",
            "specialization": "Endocrinology",
            "medical_registration_number": reg_no,
            "hospital_name": "Metro Endocrine Clinic",
            "years_of_experience": 11,
            "password": "DoctorPass!123",
            "confirm_password": "DoctorPass!123",
            "consent": True,
        },
    )
    assert reg.status_code == 201
    return reg.get_json()["user"]


def test_full_clinical_workflow(app, client):
    # 1. Register doctor (pending) and verify unverified RBAC block
    doc_user = _register_doctor(client)
    doc_id = doc_user["doctor"]["id"]

    doc_login = client.post(
        "/api/v1/auth/login",
        json={"email": "doc1@example.com", "password": "DoctorPass!123"},
    )
    assert doc_login.status_code == 200
    assert client.get("/api/v1/doctor/patients").status_code == 403
    assert client.get("/api/v1/doctor/reports").status_code == 403
    assert client.get("/api/v1/doctor/pending-reviews").status_code == 403
    assert client.get("/api/v1/appointments").status_code == 403

    # Doctor dashboard still loads safely with pending status and 0 patient stats
    doc_dash = client.get("/api/v1/doctor/dashboard")
    assert doc_dash.status_code == 200
    assert doc_dash.get_json()["doctor"]["verification_status"] == "pending"

    # 2. Admin prototype verification approves doctor
    verify_resp = client.post(
        f"/api/v1/admin/doctors/{doc_id}/verify",
        json={"verification_status": "verified"},
        headers={"X-Admin-Verification-Key": app.config["ADMIN_VERIFICATION_KEY"]},
    )
    assert verify_resp.status_code == 200
    assert verify_resp.get_json()["verification_status"] == "verified"

    # 3. Register and login patient
    pat_user = _register_and_login_patient(client)
    pat_csrf = pat_user["csrf_token"]

    # Verified doctor appears in directory
    docs_list = client.get("/api/v1/doctors")
    assert docs_list.status_code == 200
    assert len(docs_list.get_json()["doctors"]) == 1

    # 4. Patient runs ultrasound scan analysis (using real TN5000 image if available, else PNG)
    sample = get_sample_tn5000_image()
    if sample:
        img_bytes = sample.read_bytes()
        filename = "000001.jpg"
        mime = "image/jpeg"
    else:
        img_bytes = make_png_bytes(256, 256)
        filename = "scan.png"
        mime = "image/png"

    analyze_resp = client.post(
        "/api/v1/scans/analyze",
        data={
            "consent": "true",
            "image": (io.BytesIO(img_bytes), filename, mime),
        },
        content_type="multipart/form-data",
        headers={"X-CSRF-Token": pat_csrf},
    )
    assert analyze_resp.status_code == 201
    scan_data = analyze_resp.get_json()
    scan_id = scan_data["scan_id"]
    report_id = scan_data["report_id"]

    # Patient can view original, annotated images, and download PDF
    assert client.get(f"/api/v1/scans/{scan_id}/image").status_code == 200
    assert client.get(f"/api/v1/scans/{scan_id}/annotated-image").status_code == 200
    pdf_resp = client.get(f"/api/v1/reports/{report_id}/download")
    assert pdf_resp.status_code == 200
    assert pdf_resp.data.startswith(b"%PDF")

    # 5. Doctor CANNOT view report before explicit patient share
    doc_login2 = client.post(
        "/api/v1/auth/login",
        json={"email": "doc1@example.com", "password": "DoctorPass!123"},
    )
    doc_csrf = doc_login2.get_json()["user"]["csrf_token"]
    assert client.get(f"/api/v1/reports/{report_id}").status_code == 403
    assert client.get(f"/api/v1/scans/{scan_id}/image").status_code == 403

    # 6. Patient logs back in and shares report with doctor
    pat_login2 = client.post(
        "/api/v1/auth/login",
        json={"email": "pat1@example.com", "password": "PatientPass!123"},
    )
    pat_csrf = pat_login2.get_json()["user"]["csrf_token"]
    share_resp = client.post(
        f"/api/v1/reports/{report_id}/share",
        json={"doctor_id": doc_id},
        headers={"X-CSRF-Token": pat_csrf},
    )
    assert share_resp.status_code == 201

    # 7. Patient runs symptom checker (urgent + standard)
    sym_resp = client.post(
        "/api/v1/symptoms/assess",
        json={
            "selected_symptoms": ["fatigue", "neck-swelling"],
            "urgent_symptoms": [],
            "symptom_duration": 3,
            "overall_severity": 2,
            "food_cravings": "salty",
        },
        headers={"X-CSRF-Token": pat_csrf},
    )
    assert sym_resp.status_code == 201
    assert sym_resp.get_json()["assessment"]["severity"] in ("Moderate", "Severe")

    urgent_resp = client.post(
        "/api/v1/symptoms/assess",
        json={
            "selected_symptoms": ["fatigue"],
            "urgent_symptoms": ["severe-breathing-difficulty"],
            "symptom_duration": 2,
        },
        headers={"X-CSRF-Token": pat_csrf},
    )
    assert urgent_resp.status_code == 201
    assert urgent_resp.get_json()["assessment"]["urgent_flag"] is True
    assert urgent_resp.get_json()["assessment"]["severity"] == "Urgent"

    # 8. Patient books appointment & double-booking is prevented
    tomorrow = (date.today() + timedelta(days=1)).isoformat()
    appt_resp = client.post(
        "/api/v1/appointments",
        json={
            "doctor_id": doc_id,
            "appointment_date": tomorrow,
            "appointment_time": "10:00",
            "reason": "Review thyroid ultrasound report",
            "report_id": report_id,
        },
        headers={"X-CSRF-Token": pat_csrf},
    )
    assert appt_resp.status_code == 201
    appt_id = appt_resp.get_json()["appointment"]["id"]

    double_book = client.post(
        "/api/v1/appointments",
        json={
            "doctor_id": doc_id,
            "appointment_date": tomorrow,
            "appointment_time": "10:00",
            "reason": "Conflicting slot",
        },
        headers={"X-CSRF-Token": pat_csrf},
    )
    assert double_book.status_code == 409

    # 9. Doctor logs in, views authorized patient/report, submits review, confirms appointment
    doc_login3 = client.post(
        "/api/v1/auth/login",
        json={"email": "doc1@example.com", "password": "DoctorPass!123"},
    )
    doc_csrf = doc_login3.get_json()["user"]["csrf_token"]

    assert client.get(f"/api/v1/reports/{report_id}").status_code == 200
    assert client.get(f"/api/v1/scans/{scan_id}/annotated-image").status_code == 200

    review_resp = client.post(
        f"/api/v1/doctor/reports/{report_id}/review",
        json={
            "review_status": "reviewed",
            "clinical_observations": "Well-circumscribed hypoechoic nodule noted.",
            "doctor_interpretation": "Recommend follow-up ultrasound in 6 months.",
            "additional_recommendations": "Order serum TSH.",
            "follow_up_date": (date.today() + timedelta(days=180)).isoformat(),
        },
        headers={"X-CSRF-Token": doc_csrf},
    )
    assert review_resp.status_code == 200
    rev_report = review_resp.get_json()["report"]
    assert rev_report["review_status"] == "reviewed"
    assert len(rev_report["revision_history"]) == 1

    appt_confirm = client.patch(
        f"/api/v1/appointments/{appt_id}",
        json={"status": "confirmed", "doctor_response_note": "See you at 10:00."},
        headers={"X-CSRF-Token": doc_csrf},
    )
    assert appt_confirm.status_code == 200
    assert appt_confirm.get_json()["appointment"]["status"] == "confirmed"

    # 10. Patient revokes sharing and deletes scan
    pat_login3 = client.post(
        "/api/v1/auth/login",
        json={"email": "pat1@example.com", "password": "PatientPass!123"},
    )
    pat_csrf = pat_login3.get_json()["user"]["csrf_token"]

    revoke_resp = client.delete(
        f"/api/v1/reports/{report_id}/share/{doc_id}",
        headers={"X-CSRF-Token": pat_csrf},
    )
    assert revoke_resp.status_code == 200

    del_resp = client.delete(
        f"/api/v1/patient/scans/{scan_id}",
        headers={"X-CSRF-Token": pat_csrf},
    )
    assert del_resp.status_code == 200
    assert client.get(f"/api/v1/scans/{scan_id}").status_code == 404
