"""
RF-06 — Spatial association despite GPS error.

Required question 1: "How do you guarantee that each photo is linked to
the correct panel, even with a GPS error of 1 to 3 meters?"

Answer implemented here: **raw GPS is never the primary key**. Three
independent signals are combined, in order of trust:

1. Deterministic sequence / odometry (primary). The robot's onboard
   encoder + mission plan already knows it is "panel N of row R" the
   moment it takes a picture -- this is how `metadata.simulate_route`
   assigns `panel_row` / `panel_id` in the first place, and it has zero
   GPS error because it never uses GPS.
2. Grid snapping (verification / fallback). Independently, we take the
   noisy lat/lon and snap it to the *nearest known panel center* in the
   farm's as-built grid (panel pitch here is 2-3 m, i.e. larger than the
   3 m GPS error ceiling, so nearest-neighbor snapping is unambiguous in
   the vast majority of cases).
3. Disagreement flag. If the odometry-based panel and the GPS-snapped
   panel disagree, the record is flagged `spatial_conflict=True` for a
   human to review, rather than silently trusting either source -- GPS
   drift, wheel slip, or a missed frame are all real failure modes in the
   field.

This gives traceability that survives GPS error: even a satellite outage
mid-row would only affect step 2, and step 1 still places the image
correctly.
"""
from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Dict, List, Tuple

from src.metadata import (
    BASE_LAT,
    PANEL_SPACING_M,
    ROW_SPACING_M,
    ImageMetadata,
    _M_PER_DEG_LAT,
    _M_PER_DEG_LON,
    _panel_true_coords,
)


@dataclass
class SpatialResult:
    image_id: str
    panel_row: int
    panel_id: str
    gps_snapped_panel_id: str
    spatial_conflict: bool
    snap_distance_m: float


def _nearest_grid_cell(lat: float, lon: float, max_row: int, panels_per_row: int) -> Tuple[int, int, float]:
    """Brute-force nearest-neighbor search over the known farm grid.

    The grid is small enough (rows x panels_per_row) that brute force is
    simpler and just as fast as a KD-tree for a single farm; swap in
    scipy.spatial.cKDTree if the farm grows to thousands of panels
    (see required question 6, scaling discussion, in the technical report).
    """
    best = (None, None, float("inf"))
    for row in range(max_row + 1):
        for col in range(panels_per_row):
            true_lat, true_lon = _panel_true_coords(row, col)
            d_lat_m = (lat - true_lat) * _M_PER_DEG_LAT
            d_lon_m = (lon - true_lon) * _M_PER_DEG_LON
            dist = math.hypot(d_lat_m, d_lon_m)
            if dist < best[2]:
                best = (row, col, dist)
    return best


def associate(records: List[ImageMetadata], panels_per_row: int = 12) -> List[SpatialResult]:
    """Cross-check odometry-assigned panels against GPS-snapped panels."""
    max_row = max((r.panel_row for r in records), default=0)
    results: List[SpatialResult] = []
    for r in records:
        snap_row, snap_col, snap_dist = _nearest_grid_cell(
            r.latitude, r.longitude, max_row=max_row + 1, panels_per_row=panels_per_row
        )
        snapped_panel_id = f"R{snap_row:02d}-P{snap_col:02d}"
        conflict = snapped_panel_id != r.panel_id
        results.append(
            SpatialResult(
                image_id=r.image_id,
                panel_row=r.panel_row,
                panel_id=r.panel_id,
                gps_snapped_panel_id=snapped_panel_id,
                spatial_conflict=conflict,
                snap_distance_m=round(snap_dist, 2),
            )
        )
    return results


def conflict_rate(results: List[SpatialResult]) -> float:
    if not results:
        return 0.0
    return sum(1 for r in results if r.spatial_conflict) / len(results)
