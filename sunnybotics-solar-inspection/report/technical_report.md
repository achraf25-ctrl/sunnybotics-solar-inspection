# Technical Report — Solar Panel Image Capture & Condition Mapping

**Candidate:** Ashraf · **Challenge:** Sunnybotics Internship Technical Challenge
**Dataset:** 129 real photos from the provided repo (`sample_images/clean`: 41, `sample_images/damaged`: 88, incl. 10 HEIC files)

## 1. Approach

The pipeline is six stages, each independently testable:

`ingestion → metadata/route simulation → spatial association → condition analysis → priority scoring → decision + export`

- **Ingestion (RF-01):** recursive folder scan, deterministic `image_id = sha1(relative_path)`, so re-runs are stable and joinable across exports.
- **Metadata (RF-02):** the dataset ships with no location/robot/mission data, so it is **simulated**: a rectangular farm grid (row spacing 3 m, panel spacing 2 m), a serpentine robot route, and GPS with capped Gaussian noise (σ=1.5 m, max 3 m — matching the brief's stated error range). Assumptions are documented as constants in `src/metadata.py`.
- **Spatial association (RF-06):** see required question 1 below.
- **Condition analysis (RF-03):** classical OpenCV heuristics (no training data available/reliable enough to fit a model — see §4). Six categories: `clean, dirty, shadowed, damaged, glare, uncertain`.
- **Priority scoring (RF-04):** see formula below.
- **Decision logic (bonus):** maps (condition, priority) → one operational action (`flag_for_technician`, `schedule_cleaning`, `requeue_recapture`, `no_action`) so the diagnosis is directly actionable.
- **Export (RF-07):** `results.json/.csv/.geojson` + a Streamlit/Folium dashboard with filters, an interactive map, a farm-grid heatmap, and the simulated route.

## 2. Condition analysis: features and scoring

Per image (resized to 900 px max side for speed): Laplacian variance (sharpness), HSV over/under-exposure ratios, Canny edge density, a specular "glare" mask (bright + low-saturation), a relative-darkness "shadow" mask with hue-stability check, mean saturation (desaturation/dust proxy), and an adaptive-threshold contour scan for irregular anomalies (crack/hotspot candidates).

A **usability gate** runs first: blur (Laplacian var < 40), global overexposure (>45% pixels saturated), underexposure (mean V < 25), or too few edges to contain a visible panel → immediately `uncertain`. This is also where corrupted/unreadable files (including the 10 HEIC files OpenCV cannot decode) land — they never crash the run, they surface as `uncertain` / `decode_failed`.

For usable images, five weighted scores are computed (weights calibrated by comparing feature means between the `clean/` and `damaged/` folders — folder labels were used only to pick thresholds, never read at inference time). The top-scoring class wins **only if it beats the runner-up by ≥0.12**; otherwise the frame is `uncertain` (ambiguous) rather than a guess.

## 3. Priority score formula (0–100)

```
score = BASE[condition] * confidence + severity_bonus − transience_discount
```
`BASE`: damaged=90, dirty=55, uncertain=45, glare=25, shadowed=15, clean=3.
`severity_bonus` = up to +15, scaled by how strong the underlying signal was.
`transience_discount`: glare −10, shadowed −8 (both usually resolve on their own — a moving cloud or the sun's angle — so they shouldn't out-rank confirmed dirt/damage in the queue). Bands: 0–20 low, 21–50 medium, 51–80 high, 81–100 critical, per the brief.

## 4. Validation against the (weak) folder labels

Treating `damaged/` as weak ground truth: **precision 1.00, recall 0.11** (10/88 correctly flagged `damaged`, 0 false positives out of 41 `clean/` images). The system is deliberately conservative — it never called a truly clean panel "damaged" in this sample — but misses most real damage, and instead routes 27/88 damaged-folder images to `uncertain` and 18/88 to `dirty`. Overall `uncertain` rate across the full dataset: **31%**.

**Why recall is low, honestly:** many of the "damaged" photos look visually close to clean ones in plain RGB at the feature level this pipeline uses (mean saturation, edge density, sharpness) — real defects like micro-cracks or early-stage hotspots often aren't visually obvious without thermal/EL (electroluminescence) imaging. This is a genuine limitation of visible-spectrum classical CV, not a bug, and is the single biggest thing I would fix with more time/data (§6, biggest technical risk).

## 5. Required Questions

**1. Panel association despite 1–3 m GPS error?**
GPS is never the primary key. The robot's onboard **odometry / mission sequence** (it already knows "this is panel N of row R" the instant it captures, with zero GPS error) is the primary source, exactly as a real crawler's encoder + mission plan would provide it. The noisy GPS fix is *independently* snapped to the nearest panel center in the known as-built grid purely as a **cross-check**; if the two disagree, the record is flagged `spatial_conflict=True` for a human/QA pass instead of silently trusting either signal. Measured on this run: **69.8% row-level agreement** but only **38.0% panel-level agreement** between GPS-snap and odometry — because individual panels (2 m pitch) are closer together than the GPS error ceiling (3 m). This empirically confirms GPS alone cannot resolve individual-panel granularity here, which is exactly why odometry is trusted as the primary source and GPS is demoted to a coarse (row-level) sanity check.

**2. Detecting an unusable image (blurry/overexposed/panel not visible)?**
A usability gate runs before classification (§2): Laplacian-variance blur test, HSV over/under-exposure ratios, and a minimum Canny edge-density floor (a frame with almost no edges is very likely sky, ground, or an obstruction rather than a panel). Any hit routes straight to `uncertain` with the specific reason(s) recorded in `detected_issues`.

**3. Real dirt vs. a temporary shadow?**
Shadow and dust both darken a region, but a **cast shadow keeps the underlying hue roughly unchanged** (same surface, less light), while dust/dirt shifts the hue toward brown/gray and reduces saturation. The shadow score therefore requires both a dark region *and* a small hue delta between the dark region and the rest of the frame (`shadow_hue_delta`); dust/dirt scoring instead looks at frame-wide desaturation and a "dust-colored" pixel ratio that isn't localized to one dark patch. Known failure mode: colored dust (red clay, pollen) can still fool this — documented, not hidden.

**4. Metrics without complete ground truth?**
Three proxies, none requiring labeled data: (a) **confidence distribution** — a heuristic that is never confident is not useful, so we track how often the pipeline lands in the ambiguous `uncertain` bucket (31% here); (b) **weak-label spot-check** — the dataset's own folder names (`clean`/`damaged`) give a cheap, if noisy, precision/recall check (§4); (c) **spatial cross-check consistency** — the GPS-vs-odometry agreement rate (§5.1) is itself a data-quality metric independent of the vision model.

**5. Robot vs. cloud?**
**On the robot:** ingestion, the usability gate, and blur/exposure checks — cheap, and lets the robot re-shoot a bad frame immediately instead of wasting bandwidth. **In the cloud:** the fuller condition-scoring pipeline, spatial cross-checking across a whole mission, priority ranking across the entire farm, and the dashboard — these need the full day's dataset and cross-panel context (e.g., ranking priority across hundreds of panels) that a single robot doesn't have in isolation.

**6. Biggest technical risk, and scaling to thousands of panels?**
Biggest risk: the RGB-only heuristic's **low recall on real damage** (§4) — in production this is a missed-defect risk, not just a metrics footnote. Mitigation path: add a lightweight trained classifier (even a small CNN or gradient-boosted model on the same engineered features) once labeled data exists, and/or add thermal imaging for hotspot detection specifically. For scaling the *data/spatial* side to thousands of panels: replace the brute-force nearest-grid-cell search (`src/spatial.py`) with a spatial index (`scipy.spatial.cKDTree` or a proper geospatial DB/PostGIS) — it is currently O(panels) per image, fine for one farm, not for a multi-site fleet; and move image storage/processing to object storage + a job queue (one worker per mission) rather than a single local folder.

## 6. Known limitations (see also inline docstrings)

- Thresholds tuned by eye on ~130 photos from one dataset/camera; will drift on other cameras/lighting and need re-calibration.
- Dirty vs. damaged separation is the weakest link (§4) — both reduce saturation/sharpness similarly in visible light.
- Block-wise color "patchiness" was measured as a candidate damage feature but showed no reliable separation on this sample (documented in code, not used for scoring) — kept as a feature for future re-calibration rather than silently discarded.
