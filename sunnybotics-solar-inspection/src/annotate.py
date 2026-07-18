"""
RF-05 — Annotated image output.

Every processed image gets a text overlay (condition, confidence, priority
score, panel id) plus a colored border keyed to the priority band, and is
saved into outputs/annotated/. We annotate a *resized* copy (not the
original multi-megapixel photo) to keep the deliverable folder a
reasonable size and the annotation legible; the mapping back to the
original file is preserved via `image_id` in the exported results.
"""
from __future__ import annotations

import os

import cv2
import numpy as np

BAND_COLORS = {
    "critical": (0, 0, 220),     # red (BGR)
    "high": (0, 128, 255),       # orange
    "medium": (0, 220, 220),     # yellow
    "low": (0, 200, 0),          # green
}

ANNOTATE_MAX_DIM = 800


def _resize(img: np.ndarray, max_dim: int = ANNOTATE_MAX_DIM) -> np.ndarray:
    h, w = img.shape[:2]
    scale = max_dim / max(h, w)
    if scale < 1.0:
        img = cv2.resize(img, (int(w * scale), int(h * scale)), interpolation=cv2.INTER_AREA)
    return img


def annotate_and_save(
    file_path: str,
    image_id: str,
    condition: str,
    confidence: float,
    priority_score: int,
    priority_band: str,
    panel_id: str,
    detected_issues: list,
    out_dir: str,
) -> str:
    """Returns the relative output path, e.g. outputs/annotated/IMG-xxxx.jpg"""
    os.makedirs(out_dir, exist_ok=True)
    out_path = os.path.join(out_dir, f"{image_id}.jpg")

    img = cv2.imread(file_path)
    if img is None:
       
        img = np.full((450, 800, 3), 40, dtype=np.uint8)
    img = _resize(img)
    h, w = img.shape[:2]

    color = BAND_COLORS.get(priority_band, (200, 200, 200))
    thickness = max(4, w // 120)
    cv2.rectangle(img, (0, 0), (w - 1, h - 1), color, thickness)

    overlay = img.copy()
    band_h = int(h * 0.22)
    cv2.rectangle(overlay, (0, h - band_h), (w, h), (20, 20, 20), -1)
    img = cv2.addWeighted(overlay, 0.65, img, 0.35, 0)

    font = cv2.FONT_HERSHEY_SIMPLEX
    scale = max(0.5, w / 1100)
    y = h - band_h + int(28 * scale)
    line_gap = int(26 * scale)

    lines = [
        f"{panel_id}  |  {image_id}",
        f"Condition: {condition.upper()}  (conf {confidence:.2f})",
        f"Priority: {priority_score}/100 [{priority_band.upper()}]",
    ]
    if detected_issues:
        lines.append("Issues: " + ", ".join(detected_issues)[:60])

    for i, line in enumerate(lines):
        cv2.putText(
            img, line, (12, y + i * line_gap), font, scale * 0.6,
            (255, 255, 255), max(1, int(scale * 1.5)), cv2.LINE_AA,
        )

    cv2.imwrite(out_path, img)
    return out_path
