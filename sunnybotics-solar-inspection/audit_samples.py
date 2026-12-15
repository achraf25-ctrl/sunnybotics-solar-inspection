"""Inspect predictions without treating folder names as independent ground truth."""
from collections import Counter
import csv
import hashlib
from pathlib import Path
import sys

from src.condition_analysis import analyze_image
from src.ingestion import ingest_folder


def audit(root, output):
    seen = {}
    counts = Counter()
    with output.open("w", encoding="utf8", newline="") as stream:
        writer = csv.writer(stream, lineterminator="\n")
        writer.writerow(["file", "folder", "prediction", "duplicate_of"])
        for image in ingest_folder(str(root)):
            path = Path(image.file_path)
            relative = path.relative_to(root).as_posix()
            digest = hashlib.sha256(path.read_bytes()).hexdigest()
            label = path.parent.name
            result = analyze_image(image.image_id, str(path), image.readable, image.read_error)
            writer.writerow([relative, label, result.condition, seen.get(digest, "")])
            counts[label, result.condition] += 1
            seen.setdefault(digest, relative)
    print(len(seen), "distinct files", counts)


if __name__ == "__main__":
    audit(Path(sys.argv[1] if len(sys.argv) > 1 else "data/sample_images"), Path("samples.csv"))
