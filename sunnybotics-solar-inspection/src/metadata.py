"""
RF-02 — Metadata + simulated robot route.

The challenge dataset (github.com/roboticsSunnyApp/sunnybotics-solar-panel-challenge)
ships raw photos with NO location/robot/mission metadata attached. Per the
brief ("Metadata may be simulated as long as you state your assumptions"),
this module manufactures a realistic capture context for every ingested
image:

    image_id, timestamp, latitude, longitude, robot_id, mission_id,
    panel_row, panel_id

Simulation assumptions (also restated in the technical report, E5):
1. The farm is modeled as a rectangular grid of `n_rows` x `panels_per_row`
   panels, physically spaced `ROW_SPACING_M` apart between rows and
   `PANEL_SPACING_M` apart along a row (typical utility-scale fixed-tilt
   spacing).
2. A single robot ("robot_id") drives one row at a time in a boustrophedon
   ("serpentine") pattern -- left-to-right on odd rows, right-to-left on
   even rows -- which is how real crawler robots avoid an extra transit
   move between rows.
3. The image order returned by `ingestion.ingest_folder` is treated as the
   robot's actual capture order for that mission (odometry/frame-sequence
   ground truth). Every image gets assigned, in order, to the next
   (row, panel) cell of the grid, wrapping into a new mission once the
   grid is full.
4. GPS is simulated by taking the *true* panel-center coordinate and
   adding independent Gaussian noise with a 1 sigma of ~1.5 m in both
   axes, capped at +-3 m, matching the GPS error range the brief asks the
   system to be robust to (RF-06 / required question 1).
5. Timestamps advance by a fixed dwell time per panel plus the transit
   time at the end of each row, starting from `MISSION_START`.
"""
from __future__ import annotations

import math
import random
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import List

from src.ingestion import IngestedImage

ROW_SPACING_M = 3.0       
PANEL_SPACING_M = 2.0      
GPS_SIGMA_M = 1.5           
GPS_MAX_ERROR_M = 3.0       
DWELL_SECONDS = 12         
ROW_TURN_SECONDS = 90      
BASE_LAT = 34.20139         
BASE_LON = -117.38722
MISSION_START = datetime(2026, 7, 10, 6, 30, 0) 
ROBOT_ID = "TATABOT-07"


_M_PER_DEG_LAT = 111_320.0
_M_PER_DEG_LON = 111_320.0 * math.cos(math.radians(BASE_LAT))


@dataclass
class ImageMetadata:
    image_id: str
    file_path: str
    file_name: str
    timestamp: str
    latitude: float
    longitude: float
    true_latitude: float
    true_longitude: float
    gps_error_m: float
    robot_id: str
    mission_id: str
    panel_row: int
    panel_id: str
    readable: bool
    read_error: str


def _panel_true_coords(row: int, col: int) -> tuple[float, float]:
    """True (noise-free) center coordinate of grid cell (row, col)."""
    d_north_m = row * ROW_SPACING_M
    d_east_m = col * PANEL_SPACING_M
    lat = BASE_LAT + d_north_m / _M_PER_DEG_LAT
    lon = BASE_LON + d_east_m / _M_PER_DEG_LON
    return lat, lon


def _add_gps_noise(lat: float, lon: float, rng: random.Random) -> tuple[float, float, float]:
    """Add capped Gaussian GPS noise; returns (noisy_lat, noisy_lon, error_m)."""
    d_north = max(min(rng.gauss(0, GPS_SIGMA_M), GPS_MAX_ERROR_M), -GPS_MAX_ERROR_M)
    d_east = max(min(rng.gauss(0, GPS_SIGMA_M), GPS_MAX_ERROR_M), -GPS_MAX_ERROR_M)
    error_m = math.hypot(d_north, d_east)
    noisy_lat = lat + d_north / _M_PER_DEG_LAT
    noisy_lon = lon + d_east / _M_PER_DEG_LON
    return noisy_lat, noisy_lon, error_m


def simulate_route(
    images: List[IngestedImage],
    panels_per_row: int = 12,
    seed: int = 42,
) -> List[ImageMetadata]:
    """Assign every ingested image a (row, panel, GPS, timestamp) in capture order."""
    rng = random.Random(seed)
    records: List[ImageMetadata] = []

    timestamp = MISSION_START
    mission_index = 1
    for i, img in enumerate(images):
        panel_index_in_mission = i % (panels_per_row * 10_000)  
        row = panel_index_in_mission // panels_per_row
        col_in_row = panel_index_in_mission % panels_per_row

        col = col_in_row if row % 2 == 0 else (panels_per_row - 1 - col_in_row)

        true_lat, true_lon = _panel_true_coords(row, col)
        noisy_lat, noisy_lon, gps_error_m = _add_gps_noise(true_lat, true_lon, rng)

        panel_id = f"R{row:02d}-P{col:02d}"
        mission_id = f"MSN-{MISSION_START.date()}-{mission_index:02d}"

        records.append(
            ImageMetadata(
                image_id=img.image_id,
                file_path=img.file_path,
                file_name=img.file_name,
                timestamp=timestamp.isoformat(),
                latitude=round(noisy_lat, 7),
                longitude=round(noisy_lon, 7),
                true_latitude=round(true_lat, 7),
                true_longitude=round(true_lon, 7),
                gps_error_m=round(gps_error_m, 2),
                robot_id=ROBOT_ID,
                mission_id=mission_id,
                panel_row=row,
                panel_id=panel_id,
                readable=img.readable,
                read_error=img.read_error,
            )
        )

        # advance the clock
        timestamp += timedelta(seconds=DWELL_SECONDS)
        if col_in_row == panels_per_row - 1:
            timestamp += timedelta(seconds=ROW_TURN_SECONDS)

    return records
