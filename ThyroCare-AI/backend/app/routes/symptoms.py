"""
Symptom checker API routes (separate from ultrasound screening results).
"""
from __future__ import annotations

import json

from flask import Blueprint, g, jsonify, request

from app.extensions import db
from app.models import Patient, SymptomAssessment
from app.services.symptom_service import (
    DURATION_LABELS,
    EDUCATIONAL_DISCLAIMER,
    SYMPTOM_CATALOG,
    URGENT_SYMPTOM_CATALOG,
    evaluate_symptoms,
)
from app.utils.security import record_audit_log, require_role, sanitize_text

symptoms_bp = Blueprint("symptoms", __name__, url_prefix="/api/v1/symptoms")


@symptoms_bp.route("/catalog", methods=["GET"])
def symptom_catalog():
    return (
        jsonify(
            {
                "symptoms": list(SYMPTOM_CATALOG.values()),
                "urgent_symptoms": list(URGENT_SYMPTOM_CATALOG.values()),
                "durations": [{"code": k, "label": v} for k, v in DURATION_LABELS.items()],
                "disclaimer": EDUCATIONAL_DISCLAIMER,
            }
        ),
        200,
    )


@symptoms_bp.route("/assess", methods=["POST"])
@require_role("patient")
def assess_symptoms():
    patient = Patient.query.filter_by(user_id=g.current_user.id).first()
    if not patient:
        return jsonify({"error": "Patient profile not found."}), 404

    data = request.get_json(silent=True) or {}
    selected_ids = data.get("selected_symptoms") or []
    urgent_ids = data.get("urgent_symptoms") or []
    duration_code = data.get("symptom_duration")
    overall_severity = data.get("overall_severity")
    food_cravings = sanitize_text(data.get("food_cravings"), 200)

    if not isinstance(selected_ids, list) or not isinstance(urgent_ids, list):
        return jsonify({"error": "selected_symptoms and urgent_symptoms must be lists."}), 400
    if len(selected_ids) == 0 and len(urgent_ids) == 0:
        return jsonify({"error": "Please select at least one symptom to evaluate."}), 400
    try:
        duration_int = int(duration_code)
        if duration_int not in DURATION_LABELS:
            raise ValueError()
    except (TypeError, ValueError):
        return jsonify({"error": "Please select a valid symptom duration (1-4)."}), 400

    sev_int = None
    if overall_severity is not None and overall_severity != "":
        try:
            sev_int = int(overall_severity)
            if sev_int not in (1, 2, 3):
                raise ValueError()
        except (TypeError, ValueError):
            return jsonify({"error": "overall_severity must be 1, 2, or 3."}), 400

    result = evaluate_symptoms(
        selected_symptom_ids=[str(s) for s in selected_ids],
        duration_code=duration_int,
        overall_severity=sev_int,
        food_cravings=food_cravings,
        urgent_symptom_ids=[str(u) for u in urgent_ids],
    )

    assessment = SymptomAssessment(
        patient_id=patient.id,
        selected_symptoms=json.dumps(result["selected_symptoms"] + result["urgent_symptoms"]),
        symptom_duration=duration_int,
        patient_reported_severity=sev_int,
        food_cravings=food_cravings or None,
        assessment_score=result["assessment_score"],
        severity=result["severity"],
        urgent_flag=result["urgent_flag"],
        recommendations_json=json.dumps(result["recommendations"]),
    )
    db.session.add(assessment)
    record_audit_log(g.current_user.id, "symptom_assessed", "symptom_assessment", None)
    db.session.commit()

    result["id"] = assessment.id
    result["created_at"] = assessment.created_at.isoformat()
    return jsonify({"assessment": result}), 201


@symptoms_bp.route("/history", methods=["GET"])
@require_role("patient")
def symptom_history():
    patient = Patient.query.filter_by(user_id=g.current_user.id).first()
    if not patient:
        return jsonify({"error": "Patient profile not found."}), 404

    items = (
        SymptomAssessment.query.filter_by(patient_id=patient.id)
        .order_by(SymptomAssessment.created_at.desc())
        .all()
    )
    return (
        jsonify(
            {
                "assessments": [
                    {
                        "id": item.id,
                        "selected_symptoms": json.loads(item.selected_symptoms),
                        "symptom_duration": item.symptom_duration,
                        "duration_label": DURATION_LABELS.get(item.symptom_duration, "Unknown"),
                        "food_cravings": item.food_cravings,
                        "assessment_score": item.assessment_score,
                        "severity": item.severity,
                        "urgent_flag": item.urgent_flag,
                        "recommendations": json.loads(item.recommendations_json),
                        "created_at": item.created_at.isoformat(),
                    }
                    for item in items
                ],
                "disclaimer": EDUCATIONAL_DISCLAIMER,
            }
        ),
        200,
    )
