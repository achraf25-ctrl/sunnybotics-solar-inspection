# Sunnybotics solar inspection

This prototype turns a folder of panel images into an inspection queue. It assigns each image a location on a simulated route, checks that assignment against noisy simulated GPS, and exports the results with annotated images.

## Run the pipeline

The Python package lives one directory below the repository root. Use Python 3.11 and a virtual environment.

```sh
cd sunnybotics-solar-inspection
python -m pip install -r requirements.txt pytest
python -m pytest -q
python -m src.pipeline --input data/sample_images --output outputs --panels-per-row 12
```

Use a positive `--limit` for a shorter run. The route generator defaults to seed 42. The CLI writes CSV, JSON and GeoJSON. Coordinates describe the simulated grid.

## How to read a result

[Condition analysis](sunnybotics-solar-inspection/src/condition_analysis.py) uses OpenCV features including HSV values, Laplacian variance, edges and contours. The scores are heuristic. Confidence is not a calibrated probability.

[Decision rules](sunnybotics-solar-inspection/src/decision.py) flag suspected damage for a technician. Dirt at medium priority or above goes into the cleaning queue. Glare, shadows and uncertain cases call for another image.

The [tests](sunnybotics-solar-inspection/tests/test_robustness.py) cover unreadable inputs, invalid grid settings and decision rules. They do not estimate classification accuracy. The 20 input JPEGs contain 19 distinct files. The other 20 JPEGs in the repository are generated annotations.

## Sample review

Run `python audit_samples.py` from the package directory. The [per-image table](sunnybotics-solar-inspection/samples.csv) records duplicate content and compares each prediction with its folder name.

| Input folder | Clean | Dirty | Damaged | Uncertain |
|---|---:|---:|---:|---:|
| clean | 7 | 2 | 0 | 1 |
| damaged | 1 | 6 | 1 | 2 |

Only one of ten images in the damaged folder was flagged as damaged. Six were classified as dirty. The folder names are weak labels and the sample is small. Review the images before acting on any cleaning recommendation. The pipeline uses sorted folders and portable relative paths so the same input tree produces the same IDs across operating systems. Regenerate older Windows exports before joining by ID.
