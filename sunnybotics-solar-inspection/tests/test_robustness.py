"""
Robustness tests for the brief's explicit requirement:
"The system must not crash on a missing or corrupted image, incomplete
metadata, or invalid coordinates. Reasonable, documented handling is
enough."

Run with:  python -m pytest tests/ -v
"""
import os
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.condition_analysis import analyze_image
from src.ingestion import ingest_folder
from src.spatial import _nearest_grid_cell


def test_missing_file_does_not_crash():
    result = analyze_image("IMG-missing", "/tmp/this_file_does_not_exist_12345.jpg", True, "")
    assert result.condition == "uncertain"
    assert result.confidence < 0.5


def test_zero_byte_file_flagged_unreadable_by_ingestion():
    with tempfile.TemporaryDirectory() as d:
        bad_path = os.path.join(d, "empty.jpg")
        open(bad_path, "wb").close()  
        images = ingest_folder(d)
        assert len(images) == 1
        assert images[0].readable is False
        assert images[0].read_error == "zero_byte_file"


def test_corrupted_image_bytes_do_not_crash_analysis():
    with tempfile.TemporaryDirectory() as d:
        bad_path = os.path.join(d, "corrupt.jpg")
        with open(bad_path, "wb") as f:
            f.write(b"this is not a real jpeg file, just garbage bytes")
        result = analyze_image("IMG-corrupt", bad_path, True, "")
        assert result.condition == "uncertain"
        assert "decode_failed" in result.detected_issues


def test_invalid_coordinates_handled_by_nearest_grid_cell():
    
    row, col, dist = _nearest_grid_cell(lat=999.0, lon=-999.0, max_row=5, panels_per_row=6)
    assert row is not None and col is not None
    assert dist > 0


def test_ingest_folder_raises_clear_error_on_missing_folder():
    try:
        ingest_folder("/tmp/definitely_not_a_real_folder_xyz")
        assert False, "expected FileNotFoundError"
    except FileNotFoundError:
        pass


if __name__ == "__main__":
    test_missing_file_does_not_crash()
    test_zero_byte_file_flagged_unreadable_by_ingestion()
    test_corrupted_image_bytes_do_not_crash_analysis()
    test_invalid_coordinates_handled_by_nearest_grid_cell()
    test_ingest_folder_raises_clear_error_on_missing_folder()
    print("All robustness tests passed.")


def test_invalid_grid_and_limit_fail_before_reading_images(tmp_path):
    import pytest
    from src.pipeline import run_pipeline

    for settings in (dict(panels_per_row=0), dict(limit=-1), dict(limit=0)):
        with pytest.raises(ValueError, match="positive"):
            run_pipeline("missing", str(tmp_path), **settings)


def test_faults_are_never_scheduled_for_cleaning():
    from src.decision import decide_action

    for level in ("low", "medium", "high", "critical"):
        assert decide_action("damaged", level) == "flag_for_technician"
        assert decide_action("glare", level) == "requeue_recapture"


def test_nested_inputs_have_portable_ids_and_stable_order(tmp_path):
    from src.ingestion import _make_image_id

    for name in ("z", "a"):
        (tmp_path / name).mkdir()
        (tmp_path / name / "panel.png").touch()
    assert [img.image_id for img in ingest_folder(tmp_path)] == [
        _make_image_id("a/panel.png"), _make_image_id("z/panel.png")
    ]
