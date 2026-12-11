"""
YOLOv8 thyroid nodule detection service (Step 1 of the two-step pipeline).
Preserves conf=0.1 and imgsz=640 on CPU to match the trained notebook pipeline.
"""
from __future__ import annotations

from typing import Any, Dict, List, Optional

import cv2
import numpy as np

from app.services.model_loader import CLASS_MAP, DETECTION_SENTINEL


def run_yolo_detection(
    yolo_model: Any,
    image_path: str,
    conf_threshold: float = 0.1,
    imgsz: int = 640,
) -> Dict[str, Any]:
    """
    Execute YOLOv8n detection on the ultrasound image using CPU inference.

    Returns all detected bounding boxes, the highest-confidence primary detection,
    and an annotated BGR image visualizing all detected boxes.
    """
    results = yolo_model.predict(
        source=image_path,
        device="cpu",
        verbose=False,
        conf=conf_threshold,
        imgsz=imgsz,
    )

    result = results[0]
    boxes = result.boxes

    detections: List[Dict[str, Any]] = []
    primary_detection: Optional[Dict[str, Any]] = None

    if boxes is not None and len(boxes) > 0:
        conf_scores = boxes.conf.cpu().numpy()
        best_idx = int(np.argmax(conf_scores))

        for idx in range(len(boxes)):
            xyxy = boxes.xyxy[idx].cpu().numpy()
            xmin, ymin, xmax, ymax = [float(v) for v in xyxy]
            cls_id = int(boxes.cls[idx].cpu().numpy())
            conf = float(conf_scores[idx])
            bbox_w = float(xmax - xmin)
            bbox_h = float(ymax - ymin)
            is_primary = idx == best_idx

            det = {
                "index": idx,
                "xmin": xmin,
                "ymin": ymin,
                "xmax": xmax,
                "ymax": ymax,
                "bbox_width": bbox_w,
                "bbox_height": bbox_h,
                "yolo_class": cls_id,
                "class_label": CLASS_MAP.get(cls_id, f"Class {cls_id}"),
                "yolo_confidence": conf,
                "is_primary_detection": is_primary,
            }
            detections.append(det)
            if is_primary:
                primary_detection = det

    # Sort detections by confidence descending for display while preserving primary flag
    detections_sorted = sorted(detections, key=lambda d: d["yolo_confidence"], reverse=True)

    return {
        "num_detections": len(detections),
        "detections": detections_sorted,
        "primary_detection": primary_detection,
        "yolo_prediction": primary_detection["yolo_class"] if primary_detection else DETECTION_SENTINEL,
        "yolo_confidence": primary_detection["yolo_confidence"] if primary_detection else 0.0,
        "conf_threshold": conf_threshold,
        "imgsz": imgsz,
    }


def render_annotated_image(
    bgr_image: np.ndarray,
    detections: List[Dict[str, Any]],
) -> np.ndarray:
    """
    Draw every YOLO bounding box on a copy of the original ultrasound image.
    - Teal for YOLO Benign (0)
    - Red/Amber for YOLO Malignant (1)
    - Neutral banner when no nodules are detected (never claims 'Healthy')
    """
    annotated = bgr_image.copy()
    img_h, img_w = annotated.shape[:2]

    # BGR colors matching healthcare UI palette
    color_benign = (136, 148, 13)      # #0D9488 Teal
    color_malignant = (38, 38, 220)    # #DC2626 Alert Red
    color_neutral = (100, 116, 139)    # #64748B Neutral Slate

    if not detections:
        banner_h = max(28, min(40, int(img_h * 0.08)))
        overlay = annotated.copy()
        cv2.rectangle(overlay, (0, 0), (img_w, banner_h), (15, 23, 42), -1)
        annotated = cv2.addWeighted(overlay, 0.72, annotated, 0.28, 0)
        cv2.putText(
            annotated,
            "No nodule detected by AI model (clinical review advised)",
            (10, int(banner_h * 0.68)),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.48 if img_w < 500 else 0.58,
            (226, 232, 240),
            1,
            cv2.LINE_AA,
        )
        return annotated

    for det in detections:
        x1 = max(0, int(round(det["xmin"])))
        y1 = max(0, int(round(det["ymin"])))
        x2 = min(img_w - 1, int(round(det["xmax"])))
        y2 = min(img_h - 1, int(round(det["ymax"])))

        cls_id = det["yolo_class"]
        conf = det["yolo_confidence"]
        is_primary = det["is_primary_detection"]

        color = color_malignant if cls_id == 1 else (color_benign if cls_id == 0 else color_neutral)
        thickness = 3 if is_primary else 2
        cv2.rectangle(annotated, (x1, y1), (x2, y2), color, thickness)

        prefix = "Primary | " if is_primary else ""
        label_text = f"{prefix}{det['class_label']} ({conf:.2f})"
        font_scale = 0.5
        (tw, th), baseline = cv2.getTextSize(label_text, cv2.FONT_HERSHEY_SIMPLEX, font_scale, 1)

        label_y1 = max(0, y1 - th - baseline - 6)
        label_y2 = max(th + baseline + 6, y1)
        if y1 < th + baseline + 8:
            label_y1 = min(img_h - th - baseline - 6, y1)
            label_y2 = min(img_h - 1, label_y1 + th + baseline + 6)

        cv2.rectangle(annotated, (x1, label_y1), (min(img_w - 1, x1 + tw + 8), label_y2), color, -1)
        cv2.putText(
            annotated,
            label_text,
            (x1 + 4, label_y2 - baseline - 2),
            cv2.FONT_HERSHEY_SIMPLEX,
            font_scale,
            (255, 255, 255),
            1,
            cv2.LINE_AA,
        )

    return annotated
