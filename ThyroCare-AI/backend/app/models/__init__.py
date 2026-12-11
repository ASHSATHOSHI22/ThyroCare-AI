"""
Normalized relational database models for ThyroCare AI.
"""
from __future__ import annotations

import json
from datetime import datetime, timezone

from app.extensions import db


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class User(db.Model):
    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)
    full_name = db.Column(db.String(120), nullable=False)
    email = db.Column(db.String(255), unique=True, nullable=False, index=True)
    phone = db.Column(db.String(30), nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(20), nullable=False, index=True)  # patient, doctor, admin
    is_active = db.Column(db.Boolean, default=True, nullable=False)
    created_at = db.Column(db.DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at = db.Column(db.DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)
    last_login = db.Column(db.DateTime(timezone=True), nullable=True)

    patient_profile = db.relationship("Patient", back_populates="user", uselist=False, cascade="all, delete-orphan")
    doctor_profile = db.relationship("Doctor", back_populates="user", uselist=False, cascade="all, delete-orphan")
    sessions = db.relationship("UserSession", back_populates="user", cascade="all, delete-orphan")
    notifications = db.relationship("Notification", back_populates="user", cascade="all, delete-orphan")


class Patient(db.Model):
    __tablename__ = "patients"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), unique=True, nullable=False)
    patient_code = db.Column(db.String(32), unique=True, nullable=False, index=True)
    date_of_birth = db.Column(db.Date, nullable=False)
    gender = db.Column(db.String(32), nullable=True)
    created_at = db.Column(db.DateTime(timezone=True), default=utcnow, nullable=False)

    user = db.relationship("User", back_populates="patient_profile")
    scans = db.relationship("UltrasoundScan", back_populates="patient", cascade="all, delete-orphan")
    reports = db.relationship("MedicalReport", back_populates="patient", cascade="all, delete-orphan")
    symptom_assessments = db.relationship("SymptomAssessment", back_populates="patient", cascade="all, delete-orphan")
    appointments = db.relationship("Appointment", back_populates="patient", cascade="all, delete-orphan")


class Doctor(db.Model):
    __tablename__ = "doctors"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), unique=True, nullable=False)
    doctor_code = db.Column(db.String(32), unique=True, nullable=False, index=True)
    qualification = db.Column(db.String(150), nullable=False)
    specialization = db.Column(db.String(120), nullable=False, index=True)
    medical_registration_number = db.Column(db.String(80), unique=True, nullable=False)
    hospital_name = db.Column(db.String(180), nullable=False)
    years_of_experience = db.Column(db.Integer, nullable=False)
    verification_status = db.Column(db.String(20), default="pending", nullable=False, index=True)  # pending, verified, rejected
    availability_json = db.Column(db.Text, nullable=True)
    created_at = db.Column(db.DateTime(timezone=True), default=utcnow, nullable=False)

    user = db.relationship("User", back_populates="doctor_profile")
    reviewed_reports = db.relationship("MedicalReport", back_populates="doctor")
    appointments = db.relationship("Appointment", back_populates="doctor", cascade="all, delete-orphan")

    def get_availability(self) -> dict:
        if not self.availability_json:
            return {
                "days": ["Mon", "Tue", "Wed", "Thu", "Fri"],
                "slots": ["09:00", "10:00", "11:00", "14:00", "15:00", "16:00"],
            }
        try:
            return json.loads(self.availability_json)
        except Exception:
            return {"days": ["Mon", "Tue", "Wed", "Thu", "Fri"], "slots": ["09:00", "10:00", "14:00", "15:00"]}


class UserSession(db.Model):
    __tablename__ = "sessions"

    id = db.Column(db.Integer, primary_key=True)
    session_token_hash = db.Column(db.String(128), unique=True, nullable=False, index=True)
    csrf_token = db.Column(db.String(128), nullable=False)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    remember_me = db.Column(db.Boolean, default=False, nullable=False)
    created_at = db.Column(db.DateTime(timezone=True), default=utcnow, nullable=False)
    expires_at = db.Column(db.DateTime(timezone=True), nullable=False, index=True)
    revoked_at = db.Column(db.DateTime(timezone=True), nullable=True)

    user = db.relationship("User", back_populates="sessions")


class PasswordResetToken(db.Model):
    __tablename__ = "password_reset_tokens"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    token_hash = db.Column(db.String(128), unique=True, nullable=False, index=True)
    created_at = db.Column(db.DateTime(timezone=True), default=utcnow, nullable=False)
    expires_at = db.Column(db.DateTime(timezone=True), nullable=False)
    used_at = db.Column(db.DateTime(timezone=True), nullable=True)


class UltrasoundScan(db.Model):
    __tablename__ = "ultrasound_scans"

    id = db.Column(db.Integer, primary_key=True)
    scan_code = db.Column(db.String(32), unique=True, nullable=False, index=True)
    patient_id = db.Column(db.Integer, db.ForeignKey("patients.id", ondelete="CASCADE"), nullable=False, index=True)
    uploaded_by = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    original_filename = db.Column(db.String(255), nullable=True)
    original_image_path = db.Column(db.String(500), nullable=False)
    annotated_image_path = db.Column(db.String(500), nullable=True)
    image_width = db.Column(db.Integer, nullable=True)
    image_height = db.Column(db.Integer, nullable=True)
    file_size_bytes = db.Column(db.Integer, nullable=True)
    detection_count = db.Column(db.Integer, default=0, nullable=False)
    processing_status = db.Column(db.String(40), default="validating_image", nullable=False)
    patient_consent = db.Column(db.Boolean, default=True, nullable=False)
    created_at = db.Column(db.DateTime(timezone=True), default=utcnow, nullable=False, index=True)

    patient = db.relationship("Patient", back_populates="scans")
    detections = db.relationship("Detection", back_populates="scan", cascade="all, delete-orphan")
    prediction = db.relationship("Prediction", back_populates="scan", uselist=False, cascade="all, delete-orphan")
    report = db.relationship("MedicalReport", back_populates="scan", uselist=False, cascade="all, delete-orphan")


class Detection(db.Model):
    __tablename__ = "detections"

    id = db.Column(db.Integer, primary_key=True)
    scan_id = db.Column(db.Integer, db.ForeignKey("ultrasound_scans.id", ondelete="CASCADE"), nullable=False, index=True)
    bounding_box_coordinates = db.Column(db.Text, nullable=False)  # JSON string
    yolo_class = db.Column(db.Integer, nullable=False)
    yolo_confidence = db.Column(db.Float, nullable=False)
    is_primary_detection = db.Column(db.Boolean, default=False, nullable=False)

    scan = db.relationship("UltrasoundScan", back_populates="detections")

    def get_bbox(self) -> dict:
        return json.loads(self.bounding_box_coordinates)


class Prediction(db.Model):
    __tablename__ = "predictions"

    id = db.Column(db.Integer, primary_key=True)
    scan_id = db.Column(db.Integer, db.ForeignKey("ultrasound_scans.id", ondelete="CASCADE"), unique=True, nullable=False)
    yolo_prediction = db.Column(db.Integer, nullable=False)  # 0, 1, or -1 sentinel
    yolo_confidence = db.Column(db.Float, nullable=True)
    xgboost_prediction = db.Column(db.Integer, nullable=True)  # 0 or 1; None if no detection
    benign_probability = db.Column(db.Float, nullable=True)
    malignant_probability = db.Column(db.Float, nullable=True)
    model_agreement = db.Column(db.Boolean, nullable=True)
    feature_vector = db.Column(db.Text, nullable=False)  # JSON string of 23 ordered values + dict
    model_version = db.Column(db.String(120), nullable=False)
    processing_duration = db.Column(db.Float, nullable=False)
    created_at = db.Column(db.DateTime(timezone=True), default=utcnow, nullable=False)

    scan = db.relationship("UltrasoundScan", back_populates="prediction")


class MedicalReport(db.Model):
    __tablename__ = "medical_reports"

    id = db.Column(db.Integer, primary_key=True)
    report_code = db.Column(db.String(32), unique=True, nullable=False, index=True)
    scan_id = db.Column(db.Integer, db.ForeignKey("ultrasound_scans.id", ondelete="CASCADE"), unique=True, nullable=False)
    patient_id = db.Column(db.Integer, db.ForeignKey("patients.id", ondelete="CASCADE"), nullable=False, index=True)
    doctor_id = db.Column(db.Integer, db.ForeignKey("doctors.id", ondelete="SET NULL"), nullable=True, index=True)
    ai_summary = db.Column(db.Text, nullable=False)
    clinical_observations = db.Column(db.Text, nullable=True)
    doctor_interpretation = db.Column(db.Text, nullable=True)
    additional_recommendations = db.Column(db.Text, nullable=True)
    follow_up_date = db.Column(db.Date, nullable=True)
    doctor_notes = db.Column(db.Text, nullable=True)
    review_status = db.Column(db.String(40), default="pending_review", nullable=False, index=True)
    reviewed_at = db.Column(db.DateTime(timezone=True), nullable=True)
    revision_history = db.Column(db.Text, default="[]", nullable=False)
    created_at = db.Column(db.DateTime(timezone=True), default=utcnow, nullable=False, index=True)
    updated_at = db.Column(db.DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)

    scan = db.relationship("UltrasoundScan", back_populates="report")
    patient = db.relationship("Patient", back_populates="reports")
    doctor = db.relationship("Doctor", back_populates="reviewed_reports")
    access_permissions = db.relationship("RecordAccessPermission", back_populates="report", cascade="all, delete-orphan")


class SymptomAssessment(db.Model):
    __tablename__ = "symptom_assessments"

    id = db.Column(db.Integer, primary_key=True)
    patient_id = db.Column(db.Integer, db.ForeignKey("patients.id", ondelete="CASCADE"), nullable=False, index=True)
    selected_symptoms = db.Column(db.Text, nullable=False)  # JSON list
    symptom_duration = db.Column(db.Integer, nullable=False)
    patient_reported_severity = db.Column(db.Integer, nullable=True)
    food_cravings = db.Column(db.String(255), nullable=True)
    assessment_score = db.Column(db.Integer, nullable=False)
    severity = db.Column(db.String(40), nullable=False)
    urgent_flag = db.Column(db.Boolean, default=False, nullable=False)
    recommendations_json = db.Column(db.Text, nullable=False)
    created_at = db.Column(db.DateTime(timezone=True), default=utcnow, nullable=False, index=True)

    patient = db.relationship("Patient", back_populates="symptom_assessments")


class Appointment(db.Model):
    __tablename__ = "appointments"

    id = db.Column(db.Integer, primary_key=True)
    appointment_code = db.Column(db.String(32), unique=True, nullable=False, index=True)
    patient_id = db.Column(db.Integer, db.ForeignKey("patients.id", ondelete="CASCADE"), nullable=False, index=True)
    doctor_id = db.Column(db.Integer, db.ForeignKey("doctors.id", ondelete="CASCADE"), nullable=False, index=True)
    appointment_date = db.Column(db.Date, nullable=False, index=True)
    appointment_time = db.Column(db.String(20), nullable=False)
    reason = db.Column(db.Text, nullable=False)
    status = db.Column(db.String(20), default="requested", nullable=False, index=True)
    doctor_response_note = db.Column(db.Text, nullable=True)
    created_at = db.Column(db.DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at = db.Column(db.DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)

    patient = db.relationship("Patient", back_populates="appointments")
    doctor = db.relationship("Doctor", back_populates="appointments")


class RecordAccessPermission(db.Model):
    __tablename__ = "record_access_permissions"

    id = db.Column(db.Integer, primary_key=True)
    patient_id = db.Column(db.Integer, db.ForeignKey("patients.id", ondelete="CASCADE"), nullable=False, index=True)
    doctor_id = db.Column(db.Integer, db.ForeignKey("doctors.id", ondelete="CASCADE"), nullable=False, index=True)
    report_id = db.Column(db.Integer, db.ForeignKey("medical_reports.id", ondelete="CASCADE"), nullable=False, index=True)
    granted_at = db.Column(db.DateTime(timezone=True), default=utcnow, nullable=False)
    expires_at = db.Column(db.DateTime(timezone=True), nullable=True)
    revoked_at = db.Column(db.DateTime(timezone=True), nullable=True)

    report = db.relationship("MedicalReport", back_populates="access_permissions")


class Notification(db.Model):
    __tablename__ = "notifications"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    message = db.Column(db.Text, nullable=False)
    notification_type = db.Column(db.String(50), nullable=False)
    is_read = db.Column(db.Boolean, default=False, nullable=False)
    created_at = db.Column(db.DateTime(timezone=True), default=utcnow, nullable=False, index=True)

    user = db.relationship("User", back_populates="notifications")


class AuditLog(db.Model):
    __tablename__ = "audit_logs"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True)
    action = db.Column(db.String(100), nullable=False, index=True)
    resource_type = db.Column(db.String(60), nullable=False)
    resource_id = db.Column(db.String(64), nullable=True)
    details = db.Column(db.Text, nullable=True)
    timestamp = db.Column(db.DateTime(timezone=True), default=utcnow, nullable=False, index=True)
