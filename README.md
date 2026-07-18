# ☀️ Automated Solar Panel Inspection Pipeline

An end-to-end data processing and computer vision pipeline designed to ingest solar inspection data (thermal/RGB drone imagery), detect defects, perform spatial mapping, and deliver actionable insights via an interactive dashboard.

---

## 🚀 Key Features

*   **Modular Ingestion & Processing:** Streamlined data flow from raw drone feeds to structured outputs.
*   **AI Defect Detection:** Automated Computer Vision to locate hot spots, cracks, and soiling on solar panels.
*   **Spatial Mapping & Decision Logic:** Geographical pinpointing of anomalies with automated severity scoring (Critical, Major, Minor).
*   **Interactive Analytics Dashboard:** Streamlit-powered UI for real-time visualization, defect inspection, and automated report exporting.

---

## 📂 Repository Structure

```text
├── data/
│   ├── raw/                 # Incoming drone imagery (RGB/Thermal) & metadata
│   └── outputs/
│       ├── annotated/       # Images with detected bounding boxes
│       └── metrics/         # Exported CSV/JSON defect logs
├── src/
│   ├── ingestion.py         # Loads data and validates input format
│   ├── defect_detection.py  # Computer vision inference logic (AI Model)
│   ├── condition_analysis.py# Evaluates defect severity
│   ├── spatial_mapping.py   # Maps pixels to GPS coordinates
│   ├── decision.py          # Determines maintenance urgency
│   ├── export.py            # Generates reports (CSV, JSON, PDF)
│   └── pipeline.py          # Orchestrates the whole run
├── app_dashboard.py         # Streamlit interactive application
├── run.sh                   # One-click execution bash script
└── requirements.txt         # Project dependencies
