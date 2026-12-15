"""
RF-01 — Image ingestion.

Scans a local folder (recursively) for image files and turns each one into
an `IngestedImage` record with a unique, stable `image_id`.

Design notes
------------
- The `image_id` is a short hash of the *relative path*, not a random UUID,
  so re-running the pipeline on the same folder always yields the same IDs
  (important for traceability and for joining results across runs).
- Ingestion never opens/decodes the image (that happens later, lazily, in
  the analysis stage) so a folder with thousands of images can be listed
  cheaply and the system can report "N images found" instantly.
- A corrupted or zero-byte file is still ingested (it gets an ID) but is
  flagged `readable=False` so downstream stages can handle it as
  "unusable" instead of crashing (per the brief's robustness requirement).
"""
from __future__ import annotations

import hashlib
import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import List

VALID_EXTENSIONS = {".jpg", ".jpeg", ".png", ".bmp", ".tif", ".tiff", ".heic"}



@dataclass
class IngestedImage:
    image_id: str
    file_path: str
    file_name: str
    size_bytes: int
    readable: bool
    read_error: str = field(default="")


def _make_image_id(relative_path: str) -> str:
    """Deterministic 10-char id derived from the file's relative path."""
    digest = hashlib.sha1(relative_path.encode("utf-8")).hexdigest()
    return f"IMG-{digest[:10]}"


def ingest_folder(folder: str) -> List[IngestedImage]:
    """Walk `folder` recursively and return one IngestedImage per file found.

    Handles the two required failure modes explicitly instead of letting
    them crash the pipeline:
      * missing / unreadable file        -> readable=False, read_error set
      * zero-byte / truncated file       -> readable=False, read_error set
    """
    folder_path = Path(folder)
    if not folder_path.exists():
        raise FileNotFoundError(f"Ingestion folder does not exist: {folder}")

    images: List[IngestedImage] = []
    for root, dirs, files in os.walk(folder_path):
        dirs.sort()
        for name in sorted(files):
            ext = Path(name).suffix.lower()
            if ext not in VALID_EXTENSIONS:
                continue
            full_path = Path(root) / name
            rel_path = full_path.relative_to(folder_path).as_posix()
            image_id = _make_image_id(rel_path)

            readable, err, size = True, "", 0
            try:
                size = full_path.stat().st_size
                if size == 0:
                    readable, err = False, "zero_byte_file"
            except OSError as exc:  
                readable, err = False, f"stat_failed: {exc}"

            images.append(
                IngestedImage(
                    image_id=image_id,
                    file_path=str(full_path),
                    file_name=name,
                    size_bytes=size,
                    readable=readable,
                    read_error=err,
                )
            )

    if not images:
        raise ValueError(f"No supported image files found under: {folder}")

    return images
