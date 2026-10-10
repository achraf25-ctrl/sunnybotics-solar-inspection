# ☀️ Automated Solar Panel Inspection Pipeline

**An end-to-end computer vision pipeline that turns raw drone imagery (RGB + thermal) into a prioritized, geo-located maintenance report for solar farms.**

Built as a technical challenge for [Sunnybotics](https://www.sunnybotics.com), a solar panel robotics startup in California. The brief: take solar panel images, assess panel condition, and map the results so an operator knows *where to go and what to fix first*.

---

## 🎯 Problem

Inspecting large solar installations by hand is slow and expensive. Hot spots, cracked cells and soiling reduce energy output, and some faults (hot spots) are safety risks. Drones collect the data quickly, but someone still has to find the defects, locate them, and decide what matters most. This project automates that whole chain.

## ✅ What It Does

| Step | Module | Output |
|---|---|---|
| 1. Ingest | `ingestion.py` | Validated RGB/thermal images + metadata |
| 2. Detect | `defect_detection.py` | Hot spots, cracks, soiling (bounding boxes) |
| 3. Analyze | `condition_analysis.py` | OpenCV-based condition analysis, severity per defect |
| 4. Map | `spatial_mapping.py` | Pixel coordinates converted to GPS coordinates |
| 5. Decide | `decision.py` | Priority scoring: 🔴 Critical / 🟠 Major / 🟡 Minor |
| 6. Export | `export.py` | JSON, CSV and GeoJSON reports |
| 7. Visualize | `app_dashboard.py` | Interactive Streamlit + Folium dashboard |

`pipeline.py` orchestrates the full run, and `run.sh` executes it in one command.

## 🧠 Design Choices

- **Modular by design.** Each stage is its own module with a clear input and output, so any stage (for example the detector) can be swapped for a better model without touching the rest.
- **Actionable output, not just detections.** Defects are scored, ranked and geo-located, so the result is a maintenance plan rather than a pile of annotated images.
- **Standard export formats.** GeoJSON opens directly in GIS tools, and CSV/JSON plug into any other system.

### Detection approach

> TODO: write 3-4 lines on what actually runs in `defect_detection.py`. For example: "Hot spots are found by thresholding the thermal channel and filtering connected components; soiling by color/texture analysis in HSV space; cracks by edge detection and morphological filtering." Say why you chose it (no labeled dataset, speed, interpretability). If it is a trained model, name it and the dataset.

### Severity scoring

> TODO: 2-3 lines on the rules in `decision.py` and `condition_analysis.py`, for example what makes a defect Critical versus Minor (type, size, temperature difference).

---

## 🚀 Quick Start

```bash
git clone https://github.com/achraf25-ctrl/sunnybotics-solar-inspection.git
cd sunnybotics-solar-inspection
pip install -r requirements.txt

# Run the full pipeline
bash run.sh

# Launch the dashboard
streamlit run app_dashboard.py
```

Results are written to `data/outputs/`: annotated images in `annotated/` and defect logs in `metrics/`.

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

## 🛠️ Tech Stack

Python · OpenCV · NumPy · Pandas · Streamlit · Folium

---

## ⚠️ Limitations

Being upfront about the scope of this version:

- Built within the time frame of a take-home challenge, so it is a working prototype rather than a production system.
- Not benchmarked against a large labeled dataset, so detection accuracy is indicative only.
- Pixel-to-GPS mapping assumes simple geometry (straight-down imagery, flat terrain).

## 🔭 Next Steps

- Train or fine-tune a detector (for example YOLO) on a labeled solar-defect dataset and report precision/recall.
- **Robot integration:** export prioritized defect locations as waypoints so a cleaning or inspection robot (rover or drone) can navigate to them, for example as a ROS 2 node publishing a target list.
- Track defects across inspection runs to measure degradation over time.
- Process video streams in near real time instead of batches.

---

## 👤 Author

**Achraf Ismaili Alaoui**: Robotics & Connected Objects engineering student, ENIAD (Morocco)
[GitHub](https://github.com/achraf25-ctrl) · [LinkedIn](https://www.linkedin.com/in/YOUR-PROFILE)
