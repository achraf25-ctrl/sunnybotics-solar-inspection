#!/usr/bin/env bash
# One-command run: process the sample dataset end-to-end.
set -e
python3 -m src.pipeline --input data/sample_images --output outputs "$@"
echo ""
echo "Done. Results:"
echo "  outputs/results.json / .csv / .geojson"
echo "  outputs/annotated/   (one annotated image per input, RF-05)"
echo ""
echo "To explore interactively, run:"
echo "  streamlit run app_dashboard.py"
