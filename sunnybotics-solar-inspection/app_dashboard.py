"""
Bonus deliverable (E4 / RF-07 visualization) — interactive dashboard.

Run with:
    streamlit run app_dashboard.py

Shows:
- KPI summary (panels inspected, priority band breakdown, action queue)
- Filterable results table (by condition, priority band, row, action)
- An interactive Folium map of every panel, colored by priority band,
  with a popup showing the annotated thumbnail and diagnosis
- A simple "farm grid" heatmap (row x panel) as an alternative to the map
- The simulated robot route (bonus: "a simulated robot route")
"""
import json
from pathlib import Path

import folium
import pandas as pd
import streamlit as st
from streamlit_folium import st_folium

st.set_page_config(page_title="Sunnybotics — Solar Panel Condition Mapping", layout="wide")

RESULTS_PATH = Path("outputs/results.json")


@st.cache_data
def load_results():
    with open(RESULTS_PATH, "r", encoding="utf-8") as f:
        rows = json.load(f)
    df = pd.DataFrame(rows)
    df["detected_issues_str"] = df["detected_issues"].apply(
        lambda x: ", ".join(x) if isinstance(x, list) else ""
    )
    return df


if not RESULTS_PATH.exists():
    st.error(
        "No outputs/results.json found yet. Run the pipeline first:\n\n"
        "    python -m src.pipeline --input data/sample_images --output outputs"
    )
    st.stop()

df = load_results()

st.title("Sunnybotics — Solar Panel Image Capture & Condition Mapping")
st.caption(
    "Every image answers three questions: where was it taken, what diagnosis did the "
    "system produce, and what visual evidence supports it."
)

# ---- KPI row -----------------------------------------------------------
c1, c2, c3, c4, c5 = st.columns(5)
c1.metric("Images processed", len(df))
c2.metric("Clean panels", int((df["condition"] == "clean").sum()))
c3.metric("Needs cleaning", int((df["condition"] == "dirty").sum()))
c4.metric("Flagged damaged", int((df["condition"] == "damaged").sum()))
c5.metric("Uncertain / re-fly", int((df["condition"] == "uncertain").sum()))

st.divider()

st.sidebar.header("Filters")
conditions = sorted(df["condition"].unique())
bands = ["critical", "high", "medium", "low"]
rows_available = sorted(df["panel_row"].unique())

sel_conditions = st.sidebar.multiselect("Condition", conditions, default=conditions)
sel_bands = st.sidebar.multiselect("Priority band", bands, default=bands)
sel_rows = st.sidebar.multiselect("Panel row", rows_available, default=rows_available)
only_conflicts = st.sidebar.checkbox("Only show GPS/odometry spatial conflicts", value=False)

filtered = df[
    df["condition"].isin(sel_conditions)
    & df["priority_band"].isin(sel_bands)
    & df["panel_row"].isin(sel_rows)
]
if only_conflicts:
    filtered = filtered[filtered["spatial_conflict"] == True]  

st.subheader(f"Results table ({len(filtered)} / {len(df)} images)")
st.dataframe(
    filtered[
        [
            "image_id", "panel_id", "panel_row", "condition", "confidence",
            "cleaning_priority_score", "priority_band", "recommended_action",
            "detected_issues_str", "spatial_conflict", "gps_error_m", "timestamp",
        ]
    ],
    use_container_width=True,
    height=320,
)

st.divider()

left, right = st.columns([3, 2])

with left:
    st.subheader("Farm map — colored by priority")
    band_color = {"critical": "red", "high": "orange", "medium": "beige", "low": "green"}
    center_lat = filtered["latitude"].mean() if len(filtered) else df["latitude"].mean()
    center_lon = filtered["longitude"].mean() if len(filtered) else df["longitude"].mean()
    fmap = folium.Map(location=[center_lat, center_lon], zoom_start=19, tiles="OpenStreetMap")

    # Simulated robot route: draw the capture sequence as a connected line.
    route_points = list(zip(df.sort_values("timestamp")["latitude"], df.sort_values("timestamp")["longitude"]))
    folium.PolyLine(route_points, color="gray", weight=2, opacity=0.5, dash_array="4").add_to(fmap)

    for _, r in filtered.iterrows():
        popup_html = (
            f"<b>{r['panel_id']}</b> ({r['image_id']})<br>"
            f"Condition: <b>{r['condition']}</b> (conf {r['confidence']:.2f})<br>"
            f"Priority: {r['cleaning_priority_score']}/100 [{r['priority_band']}]<br>"
            f"Action: {r['recommended_action']}<br>"
            f"Issues: {r['detected_issues_str'] or 'none'}<br>"
            f"GPS error: {r['gps_error_m']} m"
        )
        folium.CircleMarker(
            location=[r["latitude"], r["longitude"]],
            radius=6,
            color=band_color.get(r["priority_band"], "blue"),
            fill=True,
            fill_opacity=0.85,
            popup=folium.Popup(popup_html, max_width=260),
        ).add_to(fmap)

    st_folium(fmap, width=None, height=520)

with right:
    st.subheader("Farm grid heatmap")
    grid = filtered.pivot_table(
        index="panel_row", columns="panel_id", values="cleaning_priority_score", aggfunc="first"
    )
    if not grid.empty:
        st.dataframe(
            grid.style.background_gradient(cmap="RdYlGn_r", vmin=0, vmax=100),
            use_container_width=True,
            height=320,
        )
    else:
        st.info("No rows match the current filters.")

    st.subheader("Action queue")
    st.bar_chart(filtered["recommended_action"].value_counts())

st.divider()
st.subheader("Selected annotated image")
options = filtered["image_id"].tolist()
if options:
    chosen = st.selectbox("Pick an image_id to inspect", options)
    row = filtered[filtered["image_id"] == chosen].iloc[0]
    img_col, meta_col = st.columns([2, 1])
    if row["annotated_image_path"] and Path(row["annotated_image_path"]).exists():
        img_col.image(row["annotated_image_path"], use_container_width=True)
    else:
        img_col.warning("No annotated image available for this record (decode failed).")
    meta_col.json(row.to_dict())
else:
    st.info("No images match the current filters.")
