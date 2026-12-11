"""
End-to-end two-step thyroid ultrasound inference pipeline:
1. Validate and load ultrasound image (preserving original coordinates and pixels)
2. Run YOLOv8n nodule detection (conf=0.1, imgsz=640, CPU)
3. Extract exact 23-feature vector from highest-confidence detection + grayscale ROI
4. Run binary XGBoost classifier (0=Benign, 1=Malignant) when nodules are detected
5. Render annotated ultrasound image and compile clinical + technical outputs
"""
from __future__ import annotations

import time
from pathlib import Path
from typing import Any, Callable, Dict, Optional

import cv2

from app.services.feature_extractor import extract_features
from app.services.model_loader import CLASS_MAP, DETECTION_SENTINEL, ModelBundle
from app.services.xgboost_classifier import run_xgboost_classification
from app.services.yolo_detector import render_annotated_image, run_yolo_detection


class PipelineUnavailableError(RuntimeError):
    """Raised when required ML model files are missing or failed validation."""


def run_inference_pipeline(
    bundle: ModelBundle,
    original_image_path: str,
    annotated_output_path: str,
    stage_callback: Optional[Callable[[str], None]] = None,
    include_fallback_xgb_for_repro: bool = False,
) -> Dict[str, Any]:
    """
    Execute the complete two-step inference pipeline on a validated ultrasound image.
    """
    if not bundle.ready or bundle.yolo_model is None or bundle.xgb_model is None:
        details = "; ".join(bundle.errors) if bundle.errors else "ML models are not loaded."
        raise PipelineUnavailableError(f"Inference disabled: {details}")

    t0 = time.perf_counter()

    def _notify(stage: str) -> None:
        if stage_callback:
            stage_callback(stage)

    _notify("validating_image")
    bgr_img = cv2.imread(original_image_path, cv2.IMREAD_COLOR)
    gray_img = cv2.imread(original_image_path, cv2.IMREAD_GRAYSCALE)
    if bgr_img is None or gray_img is None:
        raise ValueError("Unable to decode ultrasound image for inference.")

    img_h, img_w = gray_img.shape[:2]

    _notify("running_yolo_detection")
    yolo_res = run_yolo_detection(
        bundle.yolo_model,
        original_image_path,
        conf_threshold=0.1,
        imgsz=640,
    )

    _notify("extracting_roi_features")
    feat_res = extract_features(
        grayscale_image=gray_img,
        primary_box=yolo_res["primary_detection"],
        num_detections=yolo_res["num_detections"],
        feature_names=bundle.feature_names,
    )

    _notify("running_xgboost_classification")
    num_detections = yolo_res["num_detections"]
    yolo_pred = yolo_res["yolo_prediction"]

    if num_detections > 0:
        xgb_res = run_xgboost_classification(bundle.xgb_model, feat_res["feature_vector"])
        xgb_pred = xgb_res["xgboost_prediction"]
        xgb_label = xgb_res["xgboost_label"]
        benign_prob = xgb_res["benign_probability"]
        malignant_prob = xgb_res["malignant_probability"]
        model_agreement = bool(yolo_pred == xgb_pred)
        classification_status = "classified"
        clinical_message = (
            f"AI screening detected {num_detections} nodule(s). "
            f"Image-level XGBoost classification: {xgb_label}."
        )
        if not model_agreement:
            clinical_message += (
                " Note: YOLOv8 and XGBoost predictions disagree; doctor review is strongly advised."
            )
    else:
        xgb_pred = None
        xgb_label = "Inconclusive / Not Applicable"
        benign_prob = None
        malignant_prob = None
        model_agreement = None
        classification_status = "no_detection"
        clinical_message = "No nodule detected by the AI model."
        if include_fallback_xgb_for_repro:
            xgb_res = run_xgboost_classification(bundle.xgb_model, feat_res["feature_vector"])
        else:
            xgb_res = None

    _notify("generating_screening_report")
    annotated_bgr = render_annotated_image(bgr_img, yolo_res["detections"])
    Path(annotated_output_path).parent.mkdir(parents=True, exist_ok=True)
    ok = cv2.imwrite(annotated_output_path, annotated_bgr)
    if not ok:
        raise RuntimeError("Failed to write annotated ultrasound image to private storage.")

    duration_sec = round(time.perf_counter() - t0, 4)

    return {
        "image_dimensions": {"width": int(img_w), "height": int(img_h)},
        "num_detections": num_detections,
        "detections": yolo_res["detections"],
        "primary_detection": yolo_res["primary_detection"],
        "yolo_prediction": yolo_pred,
        "yolo_label": (
            "No nodule detected"
            if yolo_pred == DETECTION_SENTINEL
            else CLASS_MAP.get(yolo_pred, "Unknown")
        ),
        "yolo_confidence": yolo_res["yolo_confidence"],
        "xgboost_prediction": xgb_pred,
        "xgboost_label": xgb_label,
        "benign_probability": benign_prob,
        "malignant_probability": malignant_prob,
        "model_agreement": model_agreement,
        "classification_status": classification_status,
        "clinical_message": clinical_message,
        "feature_vector": feat_res["feature_vector"],
        "feature_dict": feat_res["feature_dict"],
        "feature_names": feat_res["feature_names"],
        "is_fallback_features": feat_res["is_fallback"],
        "reproducibility_fallback_xgb": xgb_res if num_detections == 0 else None,
        "processing_duration": duration_sec,
        "model_version": bundle.model_version,
        "annotated_image_path": annotated_output_path,
        "original_image_path": original_image_path,
        "disclaimer": (
            "This AI-generated screening result is not a medical diagnosis. "
            "Clinical interpretation by a qualified healthcare professional is required."
        ),
    }
