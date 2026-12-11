"""
Tests for ML model loading, 23-feature extraction, YOLOv8 + XGBoost pipeline,
image security validation, and ReportLab PDF generation.
"""
from __future__ import annotations

import io

import numpy as np
from werkzeug.datastructures import FileStorage

from app.services.feature_extractor import FeatureExtractionError, extract_features
from app.services.inference_pipeline import run_inference_pipeline
from app.services.model_loader import EXPECTED_FEATURE_NAMES, model_registry
from app.services.report_generator import generate_screening_pdf
from app.utils.image_security import ImageValidationError, validate_and_save_ultrasound
from tests.conftest import get_sample_tn5000_image, make_png_bytes


def test_models_load_and_ready(app):
    bundle = model_registry.get_bundle(app.config["MODEL_DIRECTORY"])
    assert bundle.ready is True
    assert bundle.device == "cpu"
    assert bundle.feature_names == EXPECTED_FEATURE_NAMES
    assert bundle.xgb_classes == [0, 1]
    assert 0 in bundle.yolo_class_names and 1 in bundle.yolo_class_names


def test_feature_extractor_23_features_and_fallback():
    gray = np.random.randint(0, 255, size=(200, 200), dtype=np.uint8)
    box = {
        "yolo_confidence": 0.85,
        "yolo_class": 1,
        "xmin": 30.0,
        "ymin": 40.0,
        "xmax": 110.0,
        "ymax": 130.0,
    }
    res = extract_features(gray, box, num_detections=2)
    assert res["is_fallback"] is False
    assert len(res["feature_vector"]) == 23
    assert res["feature_names"] == EXPECTED_FEATURE_NAMES
    assert all(np.isfinite(res["feature_vector"]))

    fallback = extract_features(gray, None, num_detections=0)
    assert fallback["is_fallback"] is True
    assert len(fallback["feature_vector"]) == 23
    assert fallback["feature_dict"]["yolo_pred_class"] == -1.0
    assert fallback["feature_dict"]["num_detections"] == 0.0

    try:
        extract_features(np.zeros((0, 0)), None, 0)
        assert False, "Expected FeatureExtractionError for empty image"
    except FeatureExtractionError:
        pass


def test_image_security_validation(tmp_path):
    # Valid PNG
    valid_fs = FileStorage(
        stream=io.BytesIO(make_png_bytes(120, 120)),
        filename="ultrasound.png",
        content_type="image/png",
    )
    fname, path, size_bytes, dims = validate_and_save_ultrasound(valid_fs, tmp_path)
    assert fname.endswith(".png")
    assert dims == (120, 120)
    assert size_bytes > 0

    # Disallowed extension
    bad_ext = FileStorage(
        stream=io.BytesIO(make_png_bytes()),
        filename="malware.exe",
    )
    try:
        validate_and_save_ultrasound(bad_ext, tmp_path)
        assert False, "Should reject disallowed extension"
    except ImageValidationError:
        pass

    # Spoofed magic bytes (text disguised as .jpg)
    spoofed = FileStorage(
        stream=io.BytesIO(b"not-a-real-jpeg-file"),
        filename="fake.jpg",
    )
    try:
        validate_and_save_ultrasound(spoofed, tmp_path)
        assert False, "Should reject invalid magic bytes"
    except ImageValidationError:
        pass

    # Tiny dimensions rejected
    tiny_fs = FileStorage(
        stream=io.BytesIO(make_png_bytes(10, 10)),
        filename="tiny.png",
    )
    try:
        validate_and_save_ultrasound(tiny_fs, tmp_path, min_dim=32)
        assert False, "Should reject undersized image"
    except ImageValidationError:
        pass


def test_real_inference_pipeline_and_pdf(app, tmp_path):
    sample_path = get_sample_tn5000_image()
    assert sample_path is not None, "Expected TN5000 sample image 000001.jpg for verification"

    bundle = model_registry.get_bundle(app.config["MODEL_DIRECTORY"])
    ann_out = tmp_path / "annotated_000001.jpg"
    result = run_inference_pipeline(bundle, str(sample_path), str(ann_out))

    assert ann_out.is_file()
    assert result["num_detections"] >= 1
    assert result["yolo_prediction"] in (0, 1)
    assert result["xgboost_prediction"] in (0, 1)
    assert len(result["feature_vector"]) == 23
    assert 0.0 <= result["benign_probability"] <= 1.0
    assert 0.0 <= result["malignant_probability"] <= 1.0

    pdf_bytes = generate_screening_pdf(
        {
            "report_code": "RPT-TEST01",
            "scan_code": "SCN-TEST01",
            "patient_name": "Jane Doe",
            "patient_code": "TC-PAT-001",
            "created_at_display": "2026-12-11 10:00 UTC",
            "model_version": result["model_version"],
            "detection_count": result["num_detections"],
            "processing_duration": result["processing_duration"],
            "original_image_path": str(sample_path),
            "annotated_image_path": str(ann_out),
            "yolo_prediction": result["yolo_prediction"],
            "yolo_confidence": result["yolo_confidence"],
            "xgboost_prediction": result["xgboost_prediction"],
            "benign_probability": result["benign_probability"],
            "malignant_probability": result["malignant_probability"],
            "model_agreement": result["model_agreement"],
            "ai_summary": result["clinical_message"],
            "detections": [
                {
                    "is_primary_detection": d["is_primary_detection"],
                    "yolo_class": d["yolo_class"],
                    "yolo_confidence": d["yolo_confidence"],
                    "bbox": d,
                }
                for d in result["detections"]
            ],
            "review_status": "pending_review",
        }
    )
    assert pdf_bytes.startswith(b"%PDF")
    assert len(pdf_bytes) > 5000
