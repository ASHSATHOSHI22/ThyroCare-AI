"""
XGBoost binary classification service (Step 2 of the two-step pipeline).
Classifies extracted 23-feature image-level ROI vectors into Benign (0) or Malignant (1).
"""
from __future__ import annotations

from typing import Any, Dict, Sequence

import numpy as np

from app.services.model_loader import CLASS_MAP


class ClassificationError(ValueError):
    """Raised when XGBoost inference receives invalid features or fails."""


def run_xgboost_classification(
    xgb_model: Any,
    feature_vector: Sequence[float],
) -> Dict[str, Any]:
    """
    Run binary XGBoost classification on the 23-dimensional feature vector.

    Returns predicted class (0=Benign, 1=Malignant) and model class probabilities.
    Note: Model probabilities are raw classifier scores, not clinically calibrated probabilities.
    """
    arr = np.asarray(feature_vector, dtype=np.float64)
    if arr.ndim != 1 or arr.shape[0] != 23:
        raise ClassificationError(
            f"Expected 1D feature vector of length 23, got shape {arr.shape}."
        )
    if not np.all(np.isfinite(arr)):
        raise ClassificationError("Feature vector contains non-finite values (NaN or Inf).")

    X = arr.reshape(1, -1)

    expected_n = getattr(xgb_model, "n_features_in_", 23)
    if expected_n is not None and int(expected_n) != 23:
        raise ClassificationError(
            f"Model expects {expected_n} features, which mismatches 23-feature input."
        )

    pred_raw = xgb_model.predict(X)
    pred_class = int(pred_raw[0])

    benign_prob = None
    malignant_prob = None
    if hasattr(xgb_model, "predict_proba"):
        proba = xgb_model.predict_proba(X)[0]
        classes = [int(c) for c in getattr(xgb_model, "classes_", [0, 1])]
        prob_map = {cls: float(p) for cls, p in zip(classes, proba)}
        benign_prob = prob_map.get(0)
        malignant_prob = prob_map.get(1)

    return {
        "xgboost_prediction": pred_class,
        "xgboost_label": CLASS_MAP.get(pred_class, "Unknown"),
        "benign_probability": benign_prob,
        "malignant_probability": malignant_prob,
    }
