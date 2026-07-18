"""
RF-04 — Cleaning / inspection priority score (0-100).

Formula
-------
    score = BASE[condition] * confidence + SEVERITY_BONUS - TRANSIENCE_DISCOUNT

* BASE[condition] encodes how operationally urgent each diagnosis is on
  its own (a damaged panel is a safety/yield risk; a clean panel needs
  nothing).
* Scaling by `confidence` means a low-confidence "damaged" call does not
  trigger the same urgency as a high-confidence one -- it still shows up,
  but ranked lower until a human/re-inspection confirms it.
* SEVERITY_BONUS adds a small amount proportional to how strong the
  underlying signal was (e.g. how much of the frame is covered in dust),
  taken straight from `condition_analysis`'s per-class scores.
* TRANSIENCE_DISCOUNT reduces the score for conditions that are likely to
  resolve on their own before a crew/robot could act on them (a shadow
  cast by a cloud or a nearby structure will move; sun glare is
  time-of-day dependent). This keeps the queue focused on things that are
  actually worth dispatching a cleaning or maintenance action for.

Bands (as specified in the brief): 0-20 low, 21-50 medium, 51-80 high,
81-100 critical.
"""
from __future__ import annotations

from typing import Dict

BASE_SCORE = {
    "damaged": 90,
    "dirty": 55,
    "uncertain": 45,   
    "glare": 25,      
    "shadowed": 15,    
    "clean": 3,
}

TRANSIENCE_DISCOUNT = {
    "glare": 10,
    "shadowed": 8,
}


def compute_priority(condition: str, confidence: float, scores: Dict[str, float]) -> int:
    base = BASE_SCORE.get(condition, 40)
    severity_bonus = 0.0
    if condition in scores:
        severity_bonus = scores[condition] * 15

    raw = base * confidence + severity_bonus - TRANSIENCE_DISCOUNT.get(condition, 0)
    return int(round(max(0, min(100, raw))))


def priority_band(score: int) -> str:
    if score <= 20:
        return "low"
    if score <= 50:
        return "medium"
    if score <= 80:
        return "high"
    return "critical"
