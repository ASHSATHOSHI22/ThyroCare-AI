"""
Exact 23-feature extraction matching the trained TN5000 notebook pipeline.
"""
from __future__ import annotations

from typing import Any, Dict, List, Optional, Sequence

import cv2
import numpy as np
import pandas as pd

from app.services.model_loader import EXPECTED_FEATURE_NAMES


class FeatureExtractionError(ValueError):
    """Raised when feature extraction receives invalid inputs or yields non-finite values."""


def _safe_float(value: Any, default: float = 0.0) -> float:
    val = float(value)
    if not np.isfinite(val):
        return default
    return val


def extract_features(
    grayscale_image: np.ndarray,
    primary_box: Optional[Dict[str, Any]],
    num_detections: int,
    feature_names: Optional[Sequence[str]] = None,
) -> Dict[str, Any]:
    """
    Extract the exact 23-dimensional feature vector expected by xgboost_thyroid_model.pkl.

    Uses original-image coordinates for bounding box geometry and grayscale ROI statistics.
    When primary_box is None (0 YOLO detections), uses the notebook's fallback image-level vector.
    """
    if grayscale_image is None or grayscale_image.ndim != 2 or grayscale_image.size == 0:
        raise FeatureExtractionError("Grayscale image must be a non-empty 2D numpy array.")

    expected_order = list(feature_names) if feature_names else list(EXPECTED_FEATURE_NAMES)
    if len(expected_order) != 23 or expected_order != EXPECTED_FEATURE_NAMES:
        raise FeatureExtractionError(
            f"Feature schema mismatch: expected 23 features in canonical order, got {len(expected_order)}."
        )

    img_h, img_w = grayscale_image.shape[:2]
    if img_h <= 0 or img_w <= 0:
        raise FeatureExtractionError("Image dimensions must be positive.")

    if primary_box is not None and num_detections > 0:
        best_conf = float(primary_box["yolo_confidence"])
        best_cls = int(primary_box["yolo_class"])
        xmin = float(primary_box["xmin"])
        ymin = float(primary_box["ymin"])
        xmax = float(primary_box["xmax"])
        ymax = float(primary_box["ymax"])

        if not all(np.isfinite([best_conf, xmin, ymin, xmax, ymax])):
            raise FeatureExtractionError("Primary bounding box contains non-finite coordinates or confidence.")
        if xmax <= xmin or ymax <= ymin:
            raise FeatureExtractionError("Invalid bounding box dimensions (xmax <= xmin or ymax <= ymin).")

        bbox_w = float(xmax - xmin)
        bbox_h = float(ymax - ymin)
        bbox_area = float(bbox_w * bbox_h)
        aspect_ratio = float(bbox_w / (bbox_h + 1e-6))
        larger_size = float(max(bbox_w, bbox_h))
        sqrt_larger_size = float(np.sqrt(max(larger_size, 0.0)))

        # Clamp ROI slicing bounds inside original image
        roi_xmin = max(0, int(xmin))
        roi_ymin = max(0, int(ymin))
        roi_xmax = min(img_w, int(xmax))
        roi_ymax = min(img_h, int(ymax))
        roi = grayscale_image[roi_ymin:roi_ymax, roi_xmin:roi_xmax]

        if roi.size > 0:
            roi_flat = roi.flatten().astype(float)
            roi_mean = float(np.mean(roi_flat))
            roi_std = float(np.std(roi_flat))
            roi_median = float(np.median(roi_flat))

            # Pandas-based skewness & kurtosis matching notebook exactly (guarding constant ROI NaNs)
            roi_skewness = _safe_float(pd.Series(roi_flat).skew(), 0.0) if len(roi_flat) > 2 else 0.0
            roi_kurtosis = _safe_float(pd.Series(roi_flat).kurtosis(), 0.0) if len(roi_flat) > 3 else 0.0

            # Histogram-based entropy
            hist, _ = np.histogram(roi_flat, bins=256, range=(0, 256), density=True)
            hist = hist + 1e-10
            roi_entropy = _safe_float(-np.sum(hist * np.log2(hist)), 0.0)

            # Sobel edge magnitude mean & std
            sobelx = cv2.Sobel(roi, cv2.CV_64F, 1, 0, ksize=3)
            sobely = cv2.Sobel(roi, cv2.CV_64F, 0, 1, ksize=3)
            edge_mag = np.sqrt(sobelx**2 + sobely**2)
            edge_mean = _safe_float(np.mean(edge_mag), 0.0)
            edge_std = _safe_float(np.std(edge_mag), 0.0)

            # Contrast (max - min)
            roi_contrast = float(np.max(roi_flat) - np.min(roi_flat))
        else:
            roi_mean = roi_std = roi_median = roi_skewness = roi_kurtosis = 0.0
            roi_entropy = edge_mean = edge_std = roi_contrast = 0.0

        feature_map = {
            "yolo_confidence": best_conf,
            "yolo_pred_class": float(best_cls),
            "bbox_width": bbox_w,
            "bbox_height": bbox_h,
            "bbox_area": bbox_area,
            "aspect_ratio": aspect_ratio,
            "larger_size": larger_size,
            "sqrt_larger_size": sqrt_larger_size,
            "rel_width": float(bbox_w / img_w),
            "rel_height": float(bbox_h / img_h),
            "rel_area": float(bbox_area / (img_w * img_h)),
            "rel_center_x": float((xmin + xmax) / 2.0 / img_w),
            "rel_center_y": float((ymin + ymax) / 2.0 / img_h),
            "roi_mean": roi_mean,
            "roi_std": roi_std,
            "roi_median": roi_median,
            "roi_skewness": roi_skewness,
            "roi_kurtosis": roi_kurtosis,
            "roi_entropy": roi_entropy,
            "edge_mean": edge_mean,
            "edge_std": edge_std,
            "roi_contrast": roi_contrast,
            "num_detections": float(num_detections),
        }
        is_fallback = False
    else:
        # Fallback image-level features matching notebook cell 25
        img_mean = _safe_float(np.mean(grayscale_image), 0.0)
        img_std = _safe_float(np.std(grayscale_image), 0.0)
        img_median = _safe_float(np.median(grayscale_image), 0.0)
        feature_map = {
            "yolo_confidence": 0.0,
            "yolo_pred_class": -1.0,
            "bbox_width": 0.0,
            "bbox_height": 0.0,
            "bbox_area": 0.0,
            "aspect_ratio": 0.0,
            "larger_size": 0.0,
            "sqrt_larger_size": 0.0,
            "rel_width": 0.0,
            "rel_height": 0.0,
            "rel_area": 0.0,
            "rel_center_x": 0.5,
            "rel_center_y": 0.5,
            "roi_mean": img_mean,
            "roi_std": img_std,
            "roi_median": img_median,
            "roi_skewness": 0.0,
            "roi_kurtosis": 0.0,
            "roi_entropy": 0.0,
            "edge_mean": 0.0,
            "edge_std": 0.0,
            "roi_contrast": 0.0,
            "num_detections": 0.0,
        }
        is_fallback = True

    vector: List[float] = [float(feature_map[name]) for name in expected_order]
    if len(vector) != 23 or not all(np.isfinite(vector)):
        raise FeatureExtractionError("Extracted feature vector has invalid dimension or non-finite values.")

    return {
        "feature_vector": vector,
        "feature_dict": {name: float(feature_map[name]) for name in expected_order},
        "feature_names": expected_order,
        "is_fallback": is_fallback,
    }
