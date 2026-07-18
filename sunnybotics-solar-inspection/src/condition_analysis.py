"""
RF-03 — Condition analysis (classical computer vision, no training data).

Why heuristics instead of a trained classifier
-----------------------------------------------
The brief explicitly allows "OpenCV, heuristics, classical machine learning,
pretrained models, or lightweight deep learning" and warns that a perfect
model is not the goal. The provided dataset only has two weak folder labels
(clean / damaged), no bounding boxes, no dirty/shadow/glare examples, and
no validation split -- not enough to train or credibly evaluate a
supervised model. A transparent, tunable, fully-explainable heuristic
pipeline is the more defensible choice here, and every threshold below is
named and justified so it can be re-tuned against real field data later.

Pipeline
--------
1. Usability gate -- reject frames that cannot be judged at all
   (too blurry, totally over/under-exposed, or no panel surface visible).
   These become category="uncertain" immediately (required category).
2. Feature extraction -- a handful of interpretable statistics from the
   grayscale/HSV/edge representations of the image.
3. Scoring -- each of the 5 remaining condition classes gets a score in
   [0, 1] from a simple weighted combination of features. The class with
   the highest score wins *only if it clearly beats the runner-up*;
   otherwise the frame is also marked "uncertain" (ambiguous), which is
   the honest thing to do with classical heuristics on real field photos.

Known limitations (see technical_report.md, "Failure cases"):
- Cannot reliably separate hail-crack micro-fractures from surface glare
  reflections at low resolution.
- "Dirty" vs "shadowed" separation uses hue-shift as the deciding signal;
  colored dust (red clay, pollen) can fool it.
- Thresholds were tuned by eye on ~130 sample images from one dataset and
  will need re-calibration per camera/lighting setup in production.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Tuple

import cv2
import numpy as np

CONDITIONS = ["clean", "dirty", "shadowed", "damaged", "glare", "uncertain"]


MAX_DIM = 900               
BLUR_VAR_THRESHOLD = 40.0     
OVEREXPOSED_RATIO_THRESHOLD = 0.45   
UNDEREXPOSED_MEAN_V = 25.0    
MIN_EDGE_DENSITY = 0.008      
AMBIGUITY_MARGIN = 0.12        


@dataclass
class ConditionResult:
    image_id: str
    condition: str
    confidence: float
    detected_issues: List[str] = field(default_factory=list)
    scores: Dict[str, float] = field(default_factory=dict)
    features: Dict[str, float] = field(default_factory=dict)


def _resize(img: np.ndarray, max_dim: int = MAX_DIM) -> np.ndarray:
    h, w = img.shape[:2]
    scale = max_dim / max(h, w)
    if scale < 1.0:
        img = cv2.resize(img, (int(w * scale), int(h * scale)), interpolation=cv2.INTER_AREA)
    return img


def _extract_features(bgr: np.ndarray) -> Dict[str, float]:
    gray = cv2.cvtColor(bgr, cv2.COLOR_BGR2GRAY)
    hsv = cv2.cvtColor(bgr, cv2.COLOR_BGR2HSV)
    h, s, v = cv2.split(hsv)
    total_px = gray.size

    laplacian_var = float(cv2.Laplacian(gray, cv2.CV_64F).var())

    overexposed_ratio = float(np.mean(v > 250))
    underexposed_ratio = float(np.mean(v < 15))
    mean_v = float(np.mean(v))
    mean_s = float(np.mean(s))

    edges = cv2.Canny(gray, 60, 150)
    edge_density = float(np.mean(edges > 0))


    glare_mask = (v > 240) & (s < 60)
    glare_ratio = float(np.mean(glare_mask))


    median_v = float(np.median(v))
    shadow_mask = (v < median_v * 0.55) & (v > 10)
    shadow_ratio = float(np.mean(shadow_mask))

    if shadow_mask.sum() > 50:
        hue_in_shadow = float(np.mean(h[shadow_mask]))
        hue_outside = float(np.mean(h[~shadow_mask])) if (~shadow_mask).sum() > 0 else hue_in_shadow
        hue_delta = abs(hue_in_shadow - hue_outside)
    else:
        hue_delta = 0.0

    local_std = float(np.std(gray))
    dust_color_mask = (s < 70) & (v > 60) & (v < 210)
    dust_ratio = float(np.mean(dust_color_mask))

    blur = cv2.GaussianBlur(gray, (5, 5), 0)
    adaptive = cv2.adaptiveThreshold(
        blur, 255, cv2.ADAPTIVE_THRESH_MEAN_C, cv2.THRESH_BINARY_INV, 25, 8
    )
    contours, _ = cv2.findContours(adaptive, cv2.RETR_LIST, cv2.CHAIN_APPROX_SIMPLE)
    anomaly_area = 0.0
    irregular_blobs = 0
    for c in contours:
        area = cv2.contourArea(c)
        if area < 40 or area > total_px * 0.2:
            continue 
        perimeter = cv2.arcLength(c, True)
        if perimeter == 0:
            continue
        circularity = 4 * np.pi * area / (perimeter ** 2)
        if circularity < 0.55:  
            anomaly_area += area
            irregular_blobs += 1
    anomaly_ratio = float(anomaly_area / total_px)

    gh, gw = bgr.shape[:2]
    n_blocks = 8
    block_means = []
    bh, bw = max(1, gh // n_blocks), max(1, gw // n_blocks)
    for by in range(n_blocks):
        for bx in range(n_blocks):
            block = bgr[by * bh:(by + 1) * bh, bx * bw:(bx + 1) * bw]
            if block.size == 0:
                continue
            block_means.append(block.reshape(-1, 3).mean(axis=0))
    block_means_arr = np.array(block_means)
    patchiness = float(np.mean(np.std(block_means_arr, axis=0))) if len(block_means) else 0.0

    return {

        "laplacian_var": laplacian_var,
        "overexposed_ratio": overexposed_ratio,
        "underexposed_ratio": underexposed_ratio,
        "mean_v": mean_v,
        "mean_s": mean_s,
        "edge_density": edge_density,
        "glare_ratio": glare_ratio,
        "shadow_ratio": shadow_ratio,
        "shadow_hue_delta": hue_delta,
        "dust_ratio": dust_ratio,
        "local_std": local_std,
        "anomaly_ratio": anomaly_ratio,
        "irregular_blobs": float(irregular_blobs),
        "patchiness": patchiness,
    }


def _usability_gate(f: Dict[str, float]) -> List[str]:
    """Return a list of reasons the image is unusable (empty = usable)."""
    reasons = []
    if f["laplacian_var"] < BLUR_VAR_THRESHOLD:
        reasons.append("blurry")
    if f["overexposed_ratio"] > OVEREXPOSED_RATIO_THRESHOLD:
        reasons.append("overexposed")
    if f["mean_v"] < UNDEREXPOSED_MEAN_V:
        reasons.append("underexposed")
    if f["edge_density"] < MIN_EDGE_DENSITY:
        reasons.append("panel_not_visible")
    return reasons


def _score_conditions(f: Dict[str, float]) -> Dict[str, float]:
    """Weighted, hand-tuned [0,1] score per condition class.

    Weights and baselines below were calibrated by measuring the mean/std
    of each feature separately over the dataset's clean/ and damaged/
    folders (see technical_report.md, "Calibration"). Folder labels were
    used only to pick thresholds/weights -- the classifier itself never
    reads the folder name at inference time.
    """
    glare = np.clip((f["glare_ratio"] - 0.03) / 0.15, 0, 1)

    shadow_strength = np.clip((f["shadow_ratio"] - 0.05) / 0.45, 0, 1)
    hue_stability = np.clip(1 - f["shadow_hue_delta"] / 25.0, 0, 1)
    shadowed = shadow_strength * (0.4 + 0.6 * hue_stability)

    desaturation = np.clip((60 - f["mean_s"]) / 30.0, 0, 1)
    anomaly = np.clip((f["anomaly_ratio"] - 0.17) / 0.15, 0, 1)
    dust_signal = np.clip((f["dust_ratio"] - 0.47) / 0.30, 0, 1)
    low_edge = np.clip((0.19 - f["edge_density"]) / 0.12, 0, 1)
    low_sharpness = np.clip((2400 - f["laplacian_var"]) / 2000.0, 0, 1)

   
    damaged = 0.45 * anomaly + 0.25 * desaturation + 0.30 * low_sharpness

    dirty = 0.35 * desaturation + 0.30 * dust_signal + 0.15 * low_edge + 0.20 * low_sharpness

    problem_signal = max(glare, shadowed, damaged, dirty)
    clean = float(np.clip(1 - problem_signal, 0, 1))

    return {
        "clean": float(clean),
        "dirty": float(dirty),
        "shadowed": float(shadowed),
        "damaged": float(damaged),
        "glare": float(glare),
    }


def analyze_image(image_id: str, file_path: str, readable: bool, read_error: str) -> ConditionResult:
    if not readable:
        return ConditionResult(
            image_id=image_id,
            condition="uncertain",
            confidence=0.05,
            detected_issues=[f"unreadable_file:{read_error}"],
            scores={},
            features={},
        )

    bgr = cv2.imread(file_path)
    if bgr is None:
        return ConditionResult(
            image_id=image_id,
            condition="uncertain",
            confidence=0.05,
            detected_issues=["decode_failed"],
            scores={},
            features={},
        )

    bgr = _resize(bgr)
    features = _extract_features(bgr)
    unusable_reasons = _usability_gate(features)

    if unusable_reasons:
        confidence = 0.6 + 0.35 * min(1.0, len(unusable_reasons) / 2)
        return ConditionResult(
            image_id=image_id,
            condition="uncertain",
            confidence=round(float(confidence), 2),
            detected_issues=unusable_reasons,
            scores={},
            features=features,
        )

    scores = _score_conditions(features)
    ranked = sorted(scores.items(), key=lambda kv: kv[1], reverse=True)
    top_label, top_score = ranked[0]
    runner_label, runner_score = ranked[1]
    margin = top_score - runner_score

    detected_issues = [k for k, v in scores.items() if v > 0.3 and k != "clean"]

    if margin < AMBIGUITY_MARGIN:
        condition = "uncertain"
        confidence = round(0.4 + margin, 2)
        detected_issues = detected_issues or [f"ambiguous_between_{top_label}_and_{runner_label}"]
    else:
        condition = top_label
        confidence = round(float(min(0.5 + top_score * 0.5, 0.98)), 2)

    return ConditionResult(
        image_id=image_id,
        condition=condition,
        confidence=confidence,
        detected_issues=detected_issues,
        scores={k: round(v, 3) for k, v in scores.items()},
        features={k: round(v, 3) for k, v in features.items()},
    )
