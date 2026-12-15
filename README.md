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

The [tests](sunnybotics-solar-inspection/tests/test_robustness.py) cover unreadable inputs, invalid grid settings and decision rules. They do not estimate classification accuracy. The 40 sample JPEGs have 39 distinct Git blob hashes, so random image-level splits could leak examples across train and test sets.
