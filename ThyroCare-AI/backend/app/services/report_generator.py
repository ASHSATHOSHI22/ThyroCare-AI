"""
ReportLab PDF generator for ThyroCare AI ultrasound screening reports.
Clearly labels unreviewed reports as AI-generated preliminary screening reports
and never fabricates doctor signatures or clinical certifications.
"""
from __future__ import annotations

import io
import json
from pathlib import Path
from typing import Any, Dict, List

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import (
    Image as RLImage,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

TEAL = colors.HexColor("#0D9488")
NAVY = colors.HexColor("#0F172A")
SLATE = colors.HexColor("#64748B")
BG_LIGHT = colors.HexColor("#F8FAFC")
BORDER = colors.HexColor("#CBD5E1")
WARN_AMBER = colors.HexColor("#D97706")
ALERT_RED = colors.HexColor("#DC2626")

CLASS_NAMES = {-1: "No nodule detected (sentinel)", 0: "Benign", 1: "Malignant"}


def _fit_image(image_path: str, max_width_mm: float = 78.0, max_height_mm: float = 65.0) -> RLImage | None:
    p = Path(image_path)
    if not p.is_file():
        return None
    try:
        from PIL import Image as PILImage

        with PILImage.open(p) as im:
            w, h = im.size
        if w <= 0 or h <= 0:
            return None
        max_w = max_width_mm * mm
        max_h = max_height_mm * mm
        scale = min(max_w / w, max_h / h)
        return RLImage(str(p), width=w * scale, height=h * scale)
    except Exception:
        return None


def generate_screening_pdf(report_data: Dict[str, Any]) -> bytes:
    """Build and return PDF bytes for a screening report."""
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        rightMargin=16 * mm,
        leftMargin=16 * mm,
        topMargin=14 * mm,
        bottomMargin=16 * mm,
        title=f"ThyroCare AI Report {report_data.get('report_code', '')}",
    )

    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        "ThyroTitle", parent=styles["Heading1"], fontSize=18, textColor=colors.white, spaceAfter=2
    )
    subtitle_style = ParagraphStyle(
        "ThyroSub", parent=styles["Normal"], fontSize=9.5, textColor=colors.HexColor("#CCFBF1")
    )
    section_style = ParagraphStyle(
        "SectionHeading", parent=styles["Heading2"], fontSize=12, textColor=NAVY, spaceBefore=10, spaceAfter=5
    )
    body_style = ParagraphStyle(
        "Body", parent=styles["Normal"], fontSize=9.5, textColor=NAVY, leading=13
    )
    muted_style = ParagraphStyle(
        "Muted", parent=styles["Normal"], fontSize=8.5, textColor=SLATE, leading=11.5
    )

    elements: List[Any] = []

    # Header banner
    review_status = report_data.get("review_status", "pending_review")
    is_reviewed = review_status in ("reviewed", "further_evaluation_recommended")
    status_banner_text = (
        f"Doctor Review Status: {review_status.replace('_', ' ').title()}"
        if is_reviewed
        else "AI-Generated Preliminary Screening Report (Not Yet Reviewed by a Doctor)"
    )

    header_table = Table(
        [
            [
                Paragraph("ThyroCare AI", title_style),
                Paragraph(
                    f"Report ID: <b>{report_data.get('report_code', 'N/A')}</b><br/>"
                    f"Screening ID: {report_data.get('scan_code', 'N/A')}",
                    ParagraphStyle("HdrRight", parent=styles["Normal"], fontSize=9, textColor=colors.white, alignment=2),
                ),
            ],
            [
                Paragraph("Intelligent Thyroid Ultrasound Screening &amp; Clinical Assistance", subtitle_style),
                Paragraph("", subtitle_style),
            ],
        ],
        colWidths=[115 * mm, 63 * mm],
    )
    header_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), NAVY),
                ("LEFTPADDING", (0, 0), (-1, -1), 10),
                ("RIGHTPADDING", (0, 0), (-1, -1), 10),
                ("TOPPADDING", (0, 0), (-1, 0), 10),
                ("BOTTOMPADDING", (0, 1), (-1, 1), 10),
                ("SPAN", (0, 1), (1, 1)),
            ]
        )
    )
    elements.append(header_table)
    elements.append(Spacer(1, 5 * mm))

    # Status callout banner
    banner_color = TEAL if is_reviewed else WARN_AMBER
    status_box = Table(
        [[Paragraph(f"<b>{status_banner_text}</b>", ParagraphStyle("St", parent=body_style, textColor=colors.white))]],
        colWidths=[178 * mm],
    )
    status_box.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), banner_color),
                ("LEFTPADDING", (0, 0), (-1, -1), 8),
                ("TOPPADDING", (0, 0), (-1, -1), 5),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
            ]
        )
    )
    elements.append(status_box)
    elements.append(Spacer(1, 4 * mm))

    # Patient & Screening Metadata
    elements.append(Paragraph("Patient &amp; Screening Details", section_style))
    meta_rows = [
        ["Patient Name", report_data.get("patient_name", "N/A"), "Patient ID", report_data.get("patient_code", "N/A")],
        ["Screening Date", report_data.get("created_at_display", "N/A"), "Model Version", report_data.get("model_version", "N/A")],
        ["Detected Nodules", str(report_data.get("detection_count", 0)), "Processing Time", f"{report_data.get('processing_duration', 0):.3f} s"],
    ]
    meta_table = Table(meta_rows, colWidths=[34 * mm, 55 * mm, 34 * mm, 55 * mm])
    meta_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (0, -1), BG_LIGHT),
                ("BACKGROUND", (2, 0), (2, -1), BG_LIGHT),
                ("GRID", (0, 0), (-1, -1), 0.5, BORDER),
                ("FONTSIZE", (0, 0), (-1, -1), 8.5),
                ("FONTNAME", (0, 0), (0, -1), "Helvetica-Bold"),
                ("FONTNAME", (2, 0), (2, -1), "Helvetica-Bold"),
                ("PADDING", (0, 0), (-1, -1), 5),
            ]
        )
    )
    elements.append(meta_table)
    elements.append(Spacer(1, 4 * mm))

    # Original and Annotated Images side by side
    elements.append(Paragraph("Ultrasound Image Comparison", section_style))
    orig_rl = _fit_image(report_data.get("original_image_path", ""))
    ann_rl = _fit_image(report_data.get("annotated_image_path", ""))
    img_table = Table(
        [
            [
                Paragraph("<b>Original Ultrasound</b>", body_style),
                Paragraph("<b>YOLOv8 Annotated Detections</b>", body_style),
            ],
            [
                orig_rl if orig_rl else Paragraph("Image unavailable", muted_style),
                ann_rl if ann_rl else Paragraph("Annotated image unavailable", muted_style),
            ],
        ],
        colWidths=[89 * mm, 89 * mm],
    )
    img_table.setStyle(
        TableStyle(
            [
                ("GRID", (0, 0), (-1, -1), 0.5, BORDER),
                ("ALIGN", (0, 0), (-1, -1), "CENTER"),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("BACKGROUND", (0, 0), (-1, 0), BG_LIGHT),
                ("PADDING", (0, 0), (-1, -1), 6),
            ]
        )
    )
    elements.append(img_table)
    elements.append(Spacer(1, 4 * mm))

    # AI Pipeline Findings
    elements.append(Paragraph("Two-Step AI Pipeline Findings", section_style))
    yolo_pred = report_data.get("yolo_prediction", -1)
    yolo_conf = report_data.get("yolo_confidence")
    xgb_pred = report_data.get("xgboost_prediction")
    benign_prob = report_data.get("benign_probability")
    malignant_prob = report_data.get("malignant_probability")
    agreement = report_data.get("model_agreement")

    if report_data.get("detection_count", 0) == 0:
        agreement_text = "Not applicable (no nodule detected by YOLOv8)"
        xgb_text = "Inconclusive / Not Applicable"
        prob_text = "Not applicable (no ROI detected)"
    else:
        agreement_text = "Models Agree" if agreement else "Models Disagree (Doctor Review Recommended)"
        xgb_text = CLASS_NAMES.get(xgb_pred, "N/A") if xgb_pred is not None else "N/A"
        b_str = f"{benign_prob * 100:.1f}%" if benign_prob is not None else "N/A"
        m_str = f"{malignant_prob * 100:.1f}%" if malignant_prob is not None else "N/A"
        prob_text = f"Benign Score: {b_str} | Malignant Score: {m_str} (uncalibrated model scores)"

    ai_rows = [
        ["Step 1: YOLOv8 Detection", f"{CLASS_NAMES.get(yolo_pred, 'Unknown')} (Detection Confidence: {yolo_conf * 100:.1f}%)" if yolo_conf is not None and yolo_pred != -1 else "No nodule detected by the AI model"],
        ["Step 2: XGBoost Classification (Image-Level)", xgb_text],
        ["XGBoost Model Scores", prob_text],
        ["Model Agreement Status", agreement_text],
        ["AI Summary", report_data.get("ai_summary", "")],
    ]
    ai_table = Table(ai_rows, colWidths=[62 * mm, 116 * mm])
    ai_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (0, -1), BG_LIGHT),
                ("GRID", (0, 0), (-1, -1), 0.5, BORDER),
                ("FONTNAME", (0, 0), (0, -1), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, -1), 8.5),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("PADDING", (0, 0), (-1, -1), 5),
            ]
        )
    )
    elements.append(ai_table)

    # Bounding boxes table if detections exist
    detections = report_data.get("detections") or []
    if detections:
        elements.append(Spacer(1, 3 * mm))
        elements.append(Paragraph("Detected Bounding Boxes (Original Image Coordinates)", section_style))
        det_rows = [["#", "Role", "YOLO Class", "Confidence", "Coordinates (xmin, ymin, xmax, ymax)"]]
        for i, d in enumerate(detections, start=1):
            bbox = d.get("bbox") or {}
            det_rows.append(
                [
                    str(i),
                    "Primary (for XGBoost)" if d.get("is_primary_detection") else "Secondary",
                    CLASS_NAMES.get(d.get("yolo_class"), "Unknown"),
                    f"{d.get('yolo_confidence', 0.0) * 100:.1f}%",
                    f"({bbox.get('xmin', 0):.0f}, {bbox.get('ymin', 0):.0f}, {bbox.get('xmax', 0):.0f}, {bbox.get('ymax', 0):.0f})",
                ]
            )
        det_table = Table(det_rows, colWidths=[10 * mm, 38 * mm, 28 * mm, 26 * mm, 76 * mm])
        det_table.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), NAVY),
                    ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                    ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                    ("GRID", (0, 0), (-1, -1), 0.5, BORDER),
                    ("FONTSIZE", (0, 0), (-1, -1), 8),
                    ("PADDING", (0, 0), (-1, -1), 4),
                ]
            )
        )
        elements.append(det_table)

    # Doctor Review Section
    elements.append(Spacer(1, 4 * mm))
    elements.append(Paragraph("Clinical Review &amp; Doctor Observations", section_style))
    if report_data.get("doctor_name") or report_data.get("clinical_observations") or report_data.get("doctor_interpretation"):
        doc_rows = [
            ["Reviewing Clinician", f"{report_data.get('doctor_name', 'N/A')} ({report_data.get('doctor_code', 'N/A')})"],
            ["Review Status", review_status.replace("_", " ").title()],
            ["Reviewed Timestamp", report_data.get("reviewed_at_display", "N/A")],
            ["Clinical Observations", report_data.get("clinical_observations") or "None recorded"],
            ["Doctor Interpretation", report_data.get("doctor_interpretation") or "None recorded"],
            ["Additional Recommendations", report_data.get("additional_recommendations") or "None recorded"],
            ["Follow-Up Date", report_data.get("follow_up_date") or "Not specified"],
        ]
        doc_table = Table(doc_rows, colWidths=[55 * mm, 123 * mm])
        doc_table.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (0, -1), BG_LIGHT),
                    ("GRID", (0, 0), (-1, -1), 0.5, BORDER),
                    ("FONTNAME", (0, 0), (0, -1), "Helvetica-Bold"),
                    ("FONTSIZE", (0, 0), (-1, -1), 8.5),
                    ("VALIGN", (0, 0), (-1, -1), "TOP"),
                    ("PADDING", (0, 0), (-1, -1), 5),
                ]
            )
        )
        elements.append(doc_table)
    else:
        elements.append(
            Paragraph(
                "This report has not yet been reviewed by a verified clinician. "
                "Share this report with a verified doctor in ThyroCare AI to receive clinical observations.",
                muted_style,
            )
        )

    # Disclaimer
    elements.append(Spacer(1, 6 * mm))
    disc_table = Table(
        [
            [
                Paragraph(
                    "<b>Medical Disclaimer:</b> This AI-generated screening result is not a medical diagnosis. "
                    "Clinical interpretation by a qualified healthcare professional is required. "
                    "Classification scores are raw model outputs and not clinically calibrated probabilities of cancer.",
                    muted_style,
                )
            ]
        ],
        colWidths=[178 * mm],
    )
    disc_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), BG_LIGHT),
                ("BOX", (0, 0), (-1, -1), 0.75, BORDER),
                ("PADDING", (0, 0), (-1, -1), 6),
            ]
        )
    )
    elements.append(disc_table)

    doc.build(elements)
    return buffer.getvalue()
