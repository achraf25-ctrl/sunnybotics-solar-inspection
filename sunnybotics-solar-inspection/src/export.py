"""
RF-07 — Export and traceability.

Writes the same set of per-image records to three formats so downstream
consumers can pick whichever fits (a dashboard reads json/csv, a GIS tool
reads geojson):

    outputs/results.json
    outputs/results.csv
    outputs/results.geojson

Every record carries the full chain required by deliverable E2:
image_id, timestamp, latitude, longitude, robot_id, mission_id,
panel_row, panel_id, condition, confidence, cleaning_priority_score,
annotated_image_path, detected_issues -- plus the spatial cross-check and
recommended action added by this pipeline as extra traceability/value.
"""
from __future__ import annotations

import csv
import json
import os
from typing import Dict, List


def to_records(rows: List[Dict]) -> List[Dict]:
    """Rows are already plain dicts; this is a hook for future normalization."""
    return rows


def write_json(rows: List[Dict], path: str) -> None:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(rows, f, indent=2, ensure_ascii=False)


def write_csv(rows: List[Dict], path: str) -> None:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    if not rows:
        return
    flat_rows = []
    for r in rows:
        flat = dict(r)
        if isinstance(flat.get("detected_issues"), list):
            flat["detected_issues"] = ";".join(flat["detected_issues"])
        flat_rows.append(flat)
    fieldnames = list(flat_rows[0].keys())
    with open(path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(flat_rows)


def write_geojson(rows: List[Dict], path: str) -> None:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    features = []
    for r in rows:
        features.append(
            {
                "type": "Feature",
                "geometry": {
                    "type": "Point",
                    "coordinates": [r.get("longitude"), r.get("latitude")],
                },
                "properties": {k: v for k, v in r.items() if k not in ("latitude", "longitude")},
            }
        )
    geojson = {"type": "FeatureCollection", "features": features}
    with open(path, "w", encoding="utf-8") as f:
        json.dump(geojson, f, indent=2, ensure_ascii=False)
