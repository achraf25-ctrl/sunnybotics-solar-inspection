# ☀️ Automated Solar Panel Inspection Pipeline

**An end-to-end computer vision pipeline that turns raw drone imagery (RGB + thermal) into a prioritized maintenance plan for solar farms.**

Built as a technical challenge for [Sunnybotics](https://www.sunnybotics.com) (solar panel cleaning robotics, California). The brief: capture solar panel images, assess panel condition, and map the results so an operator knows *where to go and what to fix first*.

<!-- TODO: add a demo GIF of the dashboard here (10-15 s, screen recording). This is the single most valuable thing you can add. -->
![Dashboard demo](docs/demo.gif)

---

## 🎯 The Problem

Inspecting large solar installations by hand is slow and expensive. Faults like hot spots, cracked cells, and soiling reduce energy output, and some (hot spots) are safety risks. Drones capture the data quickly, but someone still has to find the defects, locate them, and decide what matters most.

## 💡 What This Project Does

1. **Ingests** RGB and thermal drone images plus metadata (GPS, altitude, timestamp) and validates the input.
2. **Detects** defects on panels: hot spots, cracks, soiling.
3. **Scores severity** of each defect (🔴 Critical / 🟠 Major / 🟡 Minor).
4. **Maps** each detection from pixel coordinates to GPS coordinates.
5. **Prioritizes** maintenance by urgency.
6. **Delivers** results through an interactive dashboard and exportable reports (JSON, CSV, GeoJSON).

---

## 🖼️ Results

<!-- TODO: replace with your real outputs -->

| Input (thermal) | Detected defects | Severity map |
|---|---|---|
| ![input](docs/input_example.png) | ![annotated](docs/annotated_example.png) | ![map](docs/map_example.png) |

**Sample run** *(fill in with your real numbers)*:

| Metric | Value |
|---|---|
| Images processed | `TODO` |
| Defects found | `TODO` (X Critical, Y Major, Z Minor) |
| Processing time per image | `TODO` s |
| Precision / recall on labeled samples | `TODO` (or "not evaluated, see Limitations") |

---

## ⚙️ How It Works

```
Drone images (RGB/Thermal) + metadata
        │
        ▼
  ingestion.py ─────────► validate formats, load metadata
        │
        ▼
  defect_detection.py ──► locate hot spots / cracks / soiling
        │
        ▼
  condition_analysis.py ► OpenCV-based condition analysis, severity per defect
        │
        ▼
  spatial_mapping.py ───► pixel → GPS coordinates
        │
        ▼
  decision.py ──────────► priority scoring, maintenance urgency
        │
        ▼
  export.py ────────────► JSON / CSV / GeoJSON reports
        │
        ▼
  app_dashboard.py ─────► Streamlit + Folium interactive map
```

### Detection approach

<!-- TODO: be specific and honest. Examples of what to write:
- "Hot spots: temperature thresholding on the thermal channel + connected-component filtering."
- "Soiling: color/texture analysis in HSV space using OpenCV."
- "Cracks: edge detection + morphological filtering." or "YOLOv8 fine-tuned on <dataset>."
Explain WHY you chose this method (no labeled dataset, speed, interpretability, etc.). -->

### Severity scoring

<!-- TODO: explain the rules in 3-4 lines. Example:
Severity combines defect type, size relative to the panel, and (for thermal) temperature delta above the panel baseline. Hot spots above X °C delta are Critical. -->

---

## 🚀 Quick Start

```bash
git clone https://github.com/achraf25-ctrl/sunnybotics-solar-inspection.git
cd sunnybotics-solar-inspection
pip install -r requirements.txt

# Run the full pipeline on sample data
bash run.sh

# Launch the dashboard
streamlit run app_dashboard.py
```

Outputs are written to `data/outputs/` (annotated images + metrics logs).

---

## 📂 Repository Structure

```text
├── data/
│   ├── raw/                  # Incoming drone imagery (RGB/Thermal) & metadata
│   └── outputs/
│       ├── annotated/        # Images with detected bounding boxes
│       └── metrics/          # Exported CSV/JSON defect logs
├── src/
│   ├── ingestion.py          # Loads data and validates input format
│   ├── defect_detection.py   # Computer vision inference logic
│   ├── condition_analysis.py # Evaluates defect severity
│   ├── spatial_mapping.py    # Maps pixels to GPS coordinates
│   ├── decision.py           # Determines maintenance urgency
│   ├── export.py             # Generates reports (CSV, JSON, GeoJSON)
│   └── pipeline.py           # Orchestrates the whole run
├── app_dashboard.py          # Streamlit interactive application
├── run.sh                    # One-click execution script
└── requirements.txt          # Project dependencies
```

---

## 🛠️ Tech Stack

Python · OpenCV · NumPy · Pandas · Streamlit · Folium

<!-- TODO: add anything else you actually used (PyTorch, ultralytics, scikit-learn...) -->

---

## ⚠️ Limitations & Next Steps

Being upfront about what this version does *not* do:

- `TODO` Evaluated on a small sample / no ground-truth labels, so accuracy figures are indicative only.
- `TODO` Pixel-to-GPS mapping assumes nadir (straight-down) imagery and flat terrain.
- `TODO` Thermal readings are not radiometrically calibrated.

**Where this could go next:**

- Train or fine-tune a detector (e.g. YOLO) on a labeled solar-defect dataset and report precision/recall.
- Integrate with a robot: export defect locations as waypoints so a cleaning or inspection robot (ground rover or drone) can navigate to them, for example as a ROS 2 node publishing a prioritized target list.
- Track defects across inspection runs to measure degradation over time.
- Process video streams in real time instead of batches.

---

## 📄 Deliverables

- 📹 Demo video: `TODO link`
- 📝 Technical report: `TODO link`

---

## 👤 Author

**Achraf Ismaili Alaoui**: Robotics & Connected Objects engineering student, ENIAD (Morocco)
[GitHub](https://github.com/achraf25-ctrl) · [LinkedIn](TODO)
