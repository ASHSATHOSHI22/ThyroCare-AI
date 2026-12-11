"""
Model loader and readiness validator for ThyroCare AI.
Loads trusted administrator-provided YOLOv8 and XGBoost artifacts once on startup
and forces CPU inference for local Windows compatibility.
"""
from __future__ import annotations

import logging
import os
import pickle
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional

logger = logging.getLogger(__name__)

EXPECTED_FEATURE_NAMES: List[str] = [
    "yolo_confidence",
    "yolo_pred_class",
    "bbox_width",
    "bbox_height",
    "bbox_area",
    "aspect_ratio",
    "larger_size",
    "sqrt_larger_size",
    "rel_width",
    "rel_height",
    "rel_area",
    "rel_center_x",
    "rel_center_y",
    "roi_mean",
    "roi_std",
    "roi_median",
    "roi_skewness",
    "roi_kurtosis",
    "roi_entropy",
    "edge_mean",
    "edge_std",
    "roi_contrast",
    "num_detections",
]

CLASS_MAP: Dict[int, str] = {
    0: "Benign",
    1: "Malignant",
}

DETECTION_SENTINEL: int = -1


@dataclass
class ModelBundle:
    yolo_model: Any = None
    xgb_model: Any = None
    feature_names: List[str] = field(default_factory=list)
    ready: bool = False
    device: str = "cpu"
    model_version: str = "YOLOv8n + XGBoost v1.0 (TN5000)"
    missing_files: List[str] = field(default_factory=list)
    errors: List[str] = field(default_factory=list)
    yolo_class_names: Dict[int, str] = field(default_factory=dict)
    xgb_classes: List[int] = field(default_factory=list)
    feature_count: int = 0
    model_dir: str = ""

    def to_status_dict(self) -> Dict[str, Any]:
        return {
            "ready": self.ready,
            "inference_enabled": self.ready,
            "device": self.device,
            "model_version": self.model_version,
            "missing_files": self.missing_files,
            "errors": self.errors,
            "feature_count": self.feature_count,
            "expected_feature_count": len(EXPECTED_FEATURE_NAMES),
            "feature_names": self.feature_names,
            "class_mappings": {
                "0": "Benign",
                "1": "Malignant",
                "-1": "No YOLO detection (sentinel, not a trained disease class)",
            },
            "yolo_class_names": {str(k): v for k, v in self.yolo_class_names.items()},
            "xgb_classes": self.xgb_classes,
            "xgb_is_binary": self.xgb_classes == [0, 1],
        }


class ModelRegistry:
    """Singleton registry that loads and caches ML models once per process."""

    def __init__(self) -> None:
        self._bundle: Optional[ModelBundle] = None
        self._loaded_dir: Optional[str] = None

    def get_bundle(self, model_dir: Optional[str] = None, force_reload: bool = False) -> ModelBundle:
        target_dir = str(Path(model_dir).resolve()) if model_dir else self._loaded_dir
        if (
            not force_reload
            and self._bundle is not None
            and self._loaded_dir == target_dir
        ):
            return self._bundle
        if not target_dir:
            bundle = ModelBundle(
                ready=False,
                errors=["MODEL_DIRECTORY is not configured."],
            )
            self._bundle = bundle
            return bundle
        self._bundle = self._load_models(Path(target_dir))
        self._loaded_dir = target_dir
        return self._bundle

    def reset(self) -> None:
        self._bundle = None
        self._loaded_dir = None

    def _load_models(self, model_dir: Path) -> ModelBundle:
        bundle = ModelBundle(model_dir=str(model_dir), device="cpu")

        yolo_path = model_dir / "best.pt"
        xgb_path = model_dir / "xgboost_thyroid_model.pkl"
        features_path = model_dir / "feature_names.pkl"

        required_files = {
            "best.pt": yolo_path,
            "xgboost_thyroid_model.pkl": xgb_path,
            "feature_names.pkl": features_path,
        }

        for name, path in required_files.items():
            if not path.is_file():
                bundle.missing_files.append(name)
                bundle.errors.append(f"Missing required model file: {name}")

        if bundle.missing_files:
            logger.warning("Model loading aborted; missing files: %s", bundle.missing_files)
            return bundle

        # Validate feature_names.pkl
        try:
            with open(features_path, "rb") as f:
                feature_names = pickle.load(f)
            if not isinstance(feature_names, (list, tuple)):
                bundle.errors.append("feature_names.pkl must contain a list of feature names.")
                return bundle
            feature_names = [str(x) for x in feature_names]
            if len(feature_names) != len(EXPECTED_FEATURE_NAMES):
                bundle.errors.append(
                    f"Feature count mismatch in feature_names.pkl: expected {len(EXPECTED_FEATURE_NAMES)}, got {len(feature_names)}."
                )
                return bundle
            if feature_names != EXPECTED_FEATURE_NAMES:
                bundle.errors.append(
                    "Feature order/names in feature_names.pkl do not match expected 23-feature schema."
                )
                return bundle
            bundle.feature_names = feature_names
            bundle.feature_count = len(feature_names)
        except Exception as exc:
            logger.exception("Failed to load feature_names.pkl")
            bundle.errors.append(f"Failed to deserialize feature_names.pkl: {exc}")
            return bundle

        # Load XGBoost classifier
        try:
            with open(xgb_path, "rb") as f:
                xgb_model = pickle.load(f)
            if not hasattr(xgb_model, "predict") or not hasattr(xgb_model, "predict_proba"):
                bundle.errors.append("Loaded XGBoost artifact does not implement predict/predict_proba.")
                return bundle
            n_in = getattr(xgb_model, "n_features_in_", None)
            if n_in is not None and int(n_in) != len(feature_names):
                bundle.errors.append(
                    f"XGBoost model expects {n_in} features, but feature_names.pkl defines {len(feature_names)}."
                )
                return bundle
            classes = [int(c) for c in getattr(xgb_model, "classes_", [])]
            if classes and classes != [0, 1]:
                bundle.errors.append(
                    f"XGBoost model classes {classes} do not match expected binary classes [0, 1]."
                )
                return bundle
            bundle.xgb_model = xgb_model
            bundle.xgb_classes = classes or [0, 1]
        except Exception as exc:
            logger.exception("Failed to load xgboost_thyroid_model.pkl")
            bundle.errors.append(f"Failed to deserialize xgboost_thyroid_model.pkl: {exc}")
            return bundle

        # Load YOLOv8 model on CPU
        try:
            # Avoid writable config dir warnings in restricted environments
            if "YOLO_CONFIG_DIR" not in os.environ:
                os.environ["YOLO_CONFIG_DIR"] = str(model_dir / ".ultralytics_cache")
            from ultralytics import YOLO

            yolo_model = YOLO(str(yolo_path))
            names = getattr(yolo_model, "names", {}) or {}
            parsed_names = {int(k): str(v) for k, v in names.items()}
            if 0 not in parsed_names or 1 not in parsed_names:
                bundle.errors.append(
                    f"YOLOv8 model class names {parsed_names} missing expected binary indices 0 and 1."
                )
                return bundle
            bundle.yolo_model = yolo_model
            bundle.yolo_class_names = parsed_names
        except Exception as exc:
            logger.exception("Failed to load best.pt")
            bundle.errors.append(f"Failed to load YOLOv8 model best.pt: {exc}")
            return bundle

        bundle.ready = True
        logger.info("ThyroCare ML models loaded successfully on CPU from %s", model_dir)
        return bundle


model_registry = ModelRegistry()
