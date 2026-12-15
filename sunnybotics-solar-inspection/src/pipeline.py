"""
End-to-end pipeline: ingestion -> metadata/route simulation -> spatial
association -> condition analysis -> priority scoring -> decision logic
-> annotation -> export.

Usage
-----
    python -m src.pipeline --input data/sample_images --output outputs

Robustness
----------
Each image is processed inside its own try/except. A single corrupted
file, missing metadata, or invalid coordinate downgrades that one record
to condition="uncertain" with a logged reason -- it never stops the run
(per the brief: "the system must not crash").
"""
from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.ingestion import ingest_folder
from src.metadata import simulate_route
from src.spatial import associate
from src.condition_analysis import analyze_image
from src.priority import compute_priority, priority_band
from src.decision import decide_action
from src.annotate import annotate_and_save
from src.export import write_csv, write_geojson, write_json


def run_pipeline(input_dir: str, output_dir: str, panels_per_row: int = 12, limit: int | None = None):
    if panels_per_row < 1:
        raise ValueError("panels_per_row must be positive")
    if limit is not None and limit < 1:
        raise ValueError("limit must be positive")
    t0 = time.time()
    print(f"[1/6] Ingesting images from {input_dir} ...")
    images = ingest_folder(input_dir)
    if limit:
        images = images[:limit]
    print(f"      -> {len(images)} images found")

    print("[2/6] Simulating robot route + metadata (RF-02) ...")
    meta_records = simulate_route(images, panels_per_row=panels_per_row)

    print("[3/6] Cross-checking panel association vs GPS (RF-06) ...")
    spatial_results = associate(meta_records, panels_per_row=panels_per_row)
    spatial_by_id = {s.image_id: s for s in spatial_results}

    annotated_dir = str(Path(output_dir) / "annotated")
    rows = []
    n_errors = 0

    print(f"[4/6] Analyzing condition + scoring priority for {len(meta_records)} images ...")
    for i, rec in enumerate(meta_records, 1):
        try:
            result = analyze_image(rec.image_id, rec.file_path, rec.readable, rec.read_error)
            score = compute_priority(result.condition, result.confidence, result.scores)
            band = priority_band(score)
            action = decide_action(result.condition, band)
            annotated_path = annotate_and_save(
                file_path=rec.file_path,
                image_id=rec.image_id,
                condition=result.condition,
                confidence=result.confidence,
                priority_score=score,
                priority_band=band,
                panel_id=rec.panel_id,
                detected_issues=result.detected_issues,
                out_dir=annotated_dir,
            )
            spatial = spatial_by_id.get(rec.image_id)
            rows.append(
                {
                    "image_id": rec.image_id,
                    "file_name": rec.file_name,
                    "timestamp": rec.timestamp,
                    "latitude": rec.latitude,
                    "longitude": rec.longitude,
                    "gps_error_m": rec.gps_error_m,
                    "robot_id": rec.robot_id,
                    "mission_id": rec.mission_id,
                    "panel_row": rec.panel_row,
                    "panel_id": rec.panel_id,
                    "gps_snapped_panel_id": spatial.gps_snapped_panel_id if spatial else None,
                    "spatial_conflict": spatial.spatial_conflict if spatial else None,
                    "condition": result.condition,
                    "confidence": result.confidence,
                    "cleaning_priority_score": score,
                    "priority_band": band,
                    "recommended_action": action,
                    "annotated_image_path": annotated_path,
                    "detected_issues": result.detected_issues,
                }
            )
        except Exception as exc: 
            n_errors += 1
            rows.append(
                {
                    "image_id": rec.image_id,
                    "file_name": rec.file_name,
                    "timestamp": rec.timestamp,
                    "latitude": rec.latitude,
                    "longitude": rec.longitude,
                    "gps_error_m": rec.gps_error_m,
                    "robot_id": rec.robot_id,
                    "mission_id": rec.mission_id,
                    "panel_row": rec.panel_row,
                    "panel_id": rec.panel_id,
                    "gps_snapped_panel_id": None,
                    "spatial_conflict": None,
                    "condition": "uncertain",
                    "confidence": 0.0,
                    "cleaning_priority_score": 45,
                    "priority_band": "medium",
                    "recommended_action": "requeue_recapture",
                    "annotated_image_path": None,
                    "detected_issues": [f"pipeline_error: {exc}"],
                }
            )
        if i % 20 == 0 or i == len(meta_records):
            print(f"      -> {i}/{len(meta_records)} processed ({n_errors} errors so far)")

    print("[5/6] Exporting results.json / .csv / .geojson (RF-07) ...")
    write_json(rows, str(Path(output_dir) / "results.json"))
    write_csv(rows, str(Path(output_dir) / "results.csv"))
    write_geojson(rows, str(Path(output_dir) / "results.geojson"))

    print("[6/6] Done.")
    elapsed = time.time() - t0
    print(f"Processed {len(rows)} images in {elapsed:.1f}s "
          f"({len(rows)/elapsed:.1f} img/s) -- {n_errors} pipeline errors handled gracefully.")
    return rows


def main():
    parser = argparse.ArgumentParser(description="Sunnybotics solar panel image capture & condition mapping pipeline")
    parser.add_argument("--input", default="data/sample_images", help="Folder of images to ingest (recursive)")
    parser.add_argument("--output", default="outputs", help="Output folder for results + annotated images")
    parser.add_argument("--panels-per-row", type=int, default=12, help="Simulated farm grid width")
    parser.add_argument("--limit", type=int, default=None, help="Only process the first N images (debug)")
    args = parser.parse_args()

    run_pipeline(args.input, args.output, panels_per_row=args.panels_per_row, limit=args.limit)


if __name__ == "__main__":
    main()
