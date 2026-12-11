"""
Backend Symptom Assessment Service.
Migrated and clinically hardened from the original symptom_checker questionnaire.
Explicitly labeled as an educational, non-clinically-validated assessment.
"""
from __future__ import annotations

from typing import Any, Dict, List

SYMPTOM_CATALOG: Dict[str, Dict[str, Any]] = {
    "fatigue": {"id": "fatigue", "label": "Fatigue", "weight": 2},
    "hair-loss": {"id": "hair-loss", "label": "Hair Loss", "weight": 1},
    "mood-changes": {"id": "mood-changes", "label": "Mood Changes", "weight": 1},
    "skin-changes": {"id": "skin-changes", "label": "Dry / Oily Skin", "weight": 1},
    "weight-change": {"id": "weight-change", "label": "Unexplained Weight Change", "weight": 2},
    "temp-intolerance": {"id": "temp-intolerance", "label": "Heat / Cold Intolerance", "weight": 2},
    "heart-rate": {"id": "heart-rate", "label": "Fast / Slow Heart Rate", "weight": 3},
    "neck-swelling": {"id": "neck-swelling", "label": "Swelling in Neck / Goiter", "weight": 3},
    "muscle-weakness": {"id": "muscle-weakness", "label": "Muscle Weakness / Joint Pain", "weight": 2},
    "bowel-changes": {"id": "bowel-changes", "label": "Change in Bowel Habits", "weight": 1},
    "brain-fog": {"id": "brain-fog", "label": "Memory Problems / Brain Fog", "weight": 1},
}

URGENT_SYMPTOM_CATALOG: Dict[str, Dict[str, str]] = {
    "severe-breathing-difficulty": {
        "id": "severe-breathing-difficulty",
        "label": "Severe difficulty breathing or shortness of breath",
    },
    "difficulty-swallowing": {
        "id": "difficulty-swallowing",
        "label": "Severe difficulty swallowing (dysphagia) or choking sensation",
    },
    "rapid-neck-swelling": {
        "id": "rapid-neck-swelling",
        "label": "Rapidly enlarging neck mass or voice loss",
    },
}

DURATION_LABELS = {
    1: "Less than 1 week",
    2: "1-2 weeks",
    3: "1-4 weeks",
    4: "1 month or more",
}

EDUCATIONAL_DISCLAIMER = (
    "Educational Assessment Only: This symptom questionnaire is not clinically validated, "
    "cannot diagnose thyroid disease, and does not predict thyroid nodule malignancy. "
    "Food preferences or cravings do not establish thyroid disease severity. "
    "Consult a qualified physician for medical evaluation."
)


def evaluate_symptoms(
    selected_symptom_ids: List[str],
    duration_code: int,
    overall_severity: int | None = None,
    food_cravings: str = "",
    urgent_symptom_ids: List[str] | None = None,
) -> Dict[str, Any]:
    """
    Score selected thyroid symptoms and return safe educational wellness guidance
    or urgent-care guidance if red-flag symptoms are present.
    """
    urgent_ids = [s for s in (urgent_symptom_ids or []) if s in URGENT_SYMPTOM_CATALOG]
    valid_ids = [s for s in selected_symptom_ids if s in SYMPTOM_CATALOG]

    score = sum(SYMPTOM_CATALOG[sid]["weight"] for sid in valid_ids)
    if duration_code in DURATION_LABELS:
        score += int(duration_code)

    urgent_flag = len(urgent_ids) > 0

    if urgent_flag:
        severity = "Urgent"
        condition_summary = "Potentially Urgent Symptoms Reported"
        guidance_banner = (
            "You reported symptoms (such as breathing difficulty, swallowing difficulty, or rapid neck swelling) "
            "that warrant prompt in-person medical or urgent-care evaluation rather than routine self-care."
        )
        precautions = [
            "Seek immediate medical attention or visit an urgent care / emergency clinic if breathing or swallowing is impaired.",
            "Do not wait for routine lifestyle adjustments or scheduled screening results.",
            "Have a clinician physically examine your neck and airway.",
        ]
        diet_plan = []
        exercise_plan = []
    else:
        if score == 0:
            severity = "Mild"
            condition_summary = "Minimal Symptoms Reported"
            guidance_banner = "Maintain regular preventive check-ups and monitor any new changes."
        elif overall_severity == 3 or score >= 12:
            severity = "Severe"
            condition_summary = "High Symptom Burden Reported"
            guidance_banner = "Prompt medical consultation with a physician or endocrinologist is recommended."
        elif overall_severity == 2 or score >= 7:
            severity = "Moderate"
            condition_summary = "Moderate Thyroid-Related Symptoms Reported"
            guidance_banner = "Schedule a clinical visit and discuss thyroid function blood tests (e.g., TSH, Free T4) with your doctor."
        else:
            severity = "Mild"
            condition_summary = "Mild Symptoms Reported"
            guidance_banner = "Monitor symptoms over time and mention them at your next medical appointment."

        # Safe general nutrition ideas (non-prescriptive, no supplement dosages or medication advice)
        diet_plan = [
            {"meal": "Breakfast", "text": "Balanced whole grains such as oatmeal with fresh berries and protein.", "image": "breakfast"},
            {"meal": "Lunch", "text": "Leafy green or quinoa salad with lean protein and vegetables.", "image": "lunch"},
            {"meal": "Dinner", "text": "Lightly prepared fish or poultry with steamed seasonal vegetables.", "image": "dinner"},
            {"meal": "Snacks", "text": "Fresh fruit, plain yogurt, or unsalted nuts in moderation.", "image": "snacks"},
        ]

        if severity == "Severe":
            precautions = [
                "Schedule a prompt clinical consultation with a primary care doctor or endocrinologist.",
                "Discuss comprehensive thyroid lab evaluation rather than self-treating.",
                "Avoid taking over-the-counter supplements or herbal products without physician guidance.",
            ]
            exercise_plan = [
                {"text": "Gentle walking as tolerated (15-20 mins)", "image": "walking"},
                {"text": "Light stretching and mobility", "image": "stretching"},
                {"text": "Prioritize rest if experiencing palpitations or severe fatigue", "image": "resting"},
            ]
        elif severity == "Moderate":
            precautions = [
                "Book an appointment with your healthcare provider to review symptom duration.",
                "Ask your clinician whether thyroid panel testing or neck examination is appropriate.",
                "Consult a doctor before starting any dietary supplements.",
            ]
            exercise_plan = [
                {"text": "Brisk walking (25-30 mins)", "image": "walking"},
                {"text": "Low-impact swimming or cycling as comfortable", "image": "swimming"},
                {"text": "Rest whenever fatigued", "image": "resting"},
            ]
        else:
            precautions = [
                "Keep a symptom log noting duration, triggers, and energy levels.",
                "Share your log during your next routine medical check-up.",
            ]
            exercise_plan = [
                {"text": "Regular moderate aerobic movement as comfortable", "image": "aerobic"},
                {"text": "Mindfulness or breathing exercises for stress management", "image": "meditation"},
            ]

        if "heart-rate" in valid_ids:
            precautions.insert(0, "Report persistent heart palpitations, chest discomfort, or dizziness to a clinician promptly.")
            exercise_plan.append({"text": "Avoid strenuous high-intensity cardio until heart rate symptoms are evaluated", "image": "no_cardio"})
        if "neck-swelling" in valid_ids:
            precautions.insert(0, "Request a physical neck examination and ask your doctor whether thyroid ultrasound is warranted.")
        if "fatigue" in valid_ids and severity != "Severe":
            exercise_plan.append({"text": "Gentle restorative yoga (15-20 mins)", "image": "yoga"})
        if "cycling" in []:
            pass

    cravings_note = ""
    if food_cravings and food_cravings.strip():
        cravings_note = (
            f"You noted a preference for '{food_cravings.strip()}'. "
            "Appetite preferences do not determine thyroid disease severity; aim for balanced hydration and whole foods, "
            "and moderate excess added sugars or sodium as part of general wellness."
        )

    return {
        "selected_symptoms": [SYMPTOM_CATALOG[sid]["label"] for sid in valid_ids],
        "selected_symptom_ids": valid_ids,
        "urgent_symptoms": [URGENT_SYMPTOM_CATALOG[uid]["label"] for uid in urgent_ids],
        "urgent_flag": urgent_flag,
        "symptom_duration": duration_code,
        "duration_label": DURATION_LABELS.get(duration_code, "Unknown"),
        "assessment_score": score,
        "severity": severity,
        "condition_summary": condition_summary,
        "guidance_banner": guidance_banner,
        "recommendations": {
            "diet": diet_plan,
            "precautions": precautions,
            "exercise": exercise_plan,
            "cravings_note": cravings_note,
        },
        "disclaimer": EDUCATIONAL_DISCLAIMER,
    }
