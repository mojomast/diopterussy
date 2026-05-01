import csv
import json
import subprocess
import sys
from pathlib import Path

import pytest

from diopter.core import (
    ServiceRecord,
    analyze_capacity,
    analyze_records,
    bokeh_recommendations,
    chromatic_aberrations,
    focal_length,
    load_csv,
    render_json,
    render_markdown,
    render_text,
    sample_rows,
    score_service,
    write_sample_csv,
)


def records():
    return [
        ServiceRecord("Prime Advisory", 8000, 20, 9, 9, 8, 9, clients=1, variable_cost=300),
        ServiceRecord("Maintenance", 2000, 40, 4, 8, 7, 4, clients=5, variable_cost=200),
        ServiceRecord("Experimental AI", 3000, 30, 8, 4, 9, 7, clients=2, variable_cost=500),
    ]


def test_score_prime_focus_high_inputs():
    result = score_service(9000, 25, 9, 9, 9, 9)
    assert result.score >= 80
    assert result.band == "prime focus"
    assert result.depth_of_field == "in focus"


def test_score_bokeh_candidate_low_fit_and_enjoyment():
    result = score_service(1000, 30, 3, 4, 5, 3)
    assert result.band == "bokeh candidate"
    assert result.depth_of_field == "blurred edge"


def test_score_penalizes_excessive_hours():
    lean = score_service(6000, 20, 8, 8, 8, 8)
    overloaded = score_service(6000, 80, 8, 8, 8, 8)
    assert lean.score > overloaded.score


def test_score_reports_hourly_rate():
    result = score_service(5000, 25, 7, 7, 7, 7)
    assert result.hourly_rate == 200


def test_score_margin_rate_uses_variable_cost():
    result = score_service(1000, 10, 7, 7, 7, 7, variable_cost=250)
    assert result.margin_rate == 0.75


def test_service_record_rejects_negative_values():
    with pytest.raises(ValueError):
        ServiceRecord("Bad", -1, 1, 1, 1, 1, 1)


def test_service_record_rejects_rating_above_ten():
    with pytest.raises(ValueError):
        ServiceRecord("Bad", 1, 1, 11, 1, 1, 1)


def test_load_csv_reads_sample(tmp_path):
    path = tmp_path / "sample.csv"
    write_sample_csv(path)
    loaded = load_csv(path)
    assert len(loaded) == 5
    assert loaded[0].name == "Brand Strategy Sprint"


def test_load_csv_requires_header(tmp_path):
    path = tmp_path / "empty.csv"
    path.write_text("")
    with pytest.raises(ValueError):
        load_csv(path)


def test_load_csv_requires_columns(tmp_path):
    path = tmp_path / "bad.csv"
    path.write_text("name,revenue\nA,1\n")
    with pytest.raises(ValueError, match="missing required columns"):
        load_csv(path)


def test_load_csv_numeric_validation(tmp_path):
    path = tmp_path / "badnum.csv"
    path.write_text("name,revenue,hours,enjoyment,skill,demand,fit\nA,no,1,1,1,1,1\n")
    with pytest.raises(ValueError, match="must be numeric"):
        load_csv(path)


def test_capacity_overexposed_when_hours_exceed_available():
    cap = analyze_capacity(records(), available_hours=60)
    assert cap.utilization > 1
    assert "overexposed" in cap.aperture


def test_capacity_underfilled_when_low_utilization():
    cap = analyze_capacity([ServiceRecord("A", 1000, 10, 8, 8, 8, 8)], available_hours=100)
    assert "underfilled" in cap.aperture


def test_capacity_target_client_capacity_positive():
    cap = analyze_capacity(records(), available_hours=160)
    assert cap.target_client_capacity > 0
    assert cap.client_count == 8


def test_bokeh_flags_low_enjoyment_and_fit():
    recs = bokeh_recommendations(records())
    assert any("Maintenance" in r for r in recs)


def test_bokeh_flags_low_rate_against_median():
    recs = bokeh_recommendations(records(), median_rate=200)
    assert any("below optical floor" in r for r in recs)


def test_chromatic_high_revenue_low_enjoyment():
    warnings = chromatic_aberrations([ServiceRecord("Cash Cow", 7000, 20, 3, 8, 7, 7)])
    assert any("high revenue but low enjoyment" in w for w in warnings)


def test_chromatic_high_demand_low_skill():
    warnings = chromatic_aberrations([ServiceRecord("Trend", 1000, 10, 8, 4, 9, 8)])
    assert any("demand is ahead of skill" in w for w in warnings)


def test_chromatic_high_hours_low_margin():
    warnings = chromatic_aberrations([ServiceRecord("Grind", 5000, 40, 6, 6, 6, 6, variable_cost=4000)])
    assert any("high hours with low margin" in w for w in warnings)


def test_focal_length_single_is_prime():
    assert "prime lens" in focal_length([records()[0]])


def test_focal_length_wide_angle_for_uneven_skills():
    assert "wide-angle" in focal_length([
        ServiceRecord("A", 1, 1, 5, 1, 5, 5),
        ServiceRecord("B", 1, 1, 5, 10, 5, 5),
    ])


def test_analyze_records_builds_full_report():
    report = analyze_records(records())
    assert report.sample_size == 3
    assert report.services[0]["name"] == "Prime Advisory"
    assert report.recommendations
    assert isinstance(report.depth_of_field_summary, dict)


def test_analyze_records_rejects_empty():
    with pytest.raises(ValueError):
        analyze_records([])


def test_render_json_is_parseable():
    text = render_json(analyze_records(records()))
    data = json.loads(text)
    assert data["sample_size"] == 3
    assert "capacity" in data


def test_render_markdown_contains_sections():
    text = render_markdown(analyze_records(records()))
    assert text.startswith("# Diopter Lens Prescription")
    assert "## Bokeh / Pruning" in text
    assert "| Service | Score |" in text


def test_render_text_contains_lens_prescription():
    text = render_text(analyze_records(records()))
    assert "Diopter Lens Prescription" in text
    assert "Chromatic aberration warnings" in text


def test_sample_rows_have_required_columns():
    rows = sample_rows()
    required = {"name", "revenue", "hours", "enjoyment", "skill", "demand", "fit"}
    assert required <= set(rows[0])


def test_cli_help_module():
    proc = subprocess.run([sys.executable, "-m", "diopter", "--help"], text=True, capture_output=True)
    assert proc.returncode == 0
    assert "analyze" in proc.stdout


def test_cli_sample_and_analyze_json(tmp_path):
    csv_path = tmp_path / "sample.csv"
    proc = subprocess.run([sys.executable, "-m", "diopter", "sample", "--output", str(csv_path)], text=True, capture_output=True)
    assert proc.returncode == 0
    assert csv_path.exists()
    proc = subprocess.run([sys.executable, "-m", "diopter", "analyze", str(csv_path), "--format", "json"], text=True, capture_output=True)
    assert proc.returncode == 0
    assert json.loads(proc.stdout)["sample_size"] == 5


def test_cli_score_text():
    proc = subprocess.run([
        sys.executable, "-m", "diopter", "score", "--revenue", "6000", "--hours", "20",
        "--enjoyment", "8", "--skill", "8", "--demand", "8", "--fit", "8"
    ], text=True, capture_output=True)
    assert proc.returncode == 0
    assert "Score:" in proc.stdout


def test_cli_score_json():
    proc = subprocess.run([
        sys.executable, "-m", "diopter", "score", "--revenue", "6000", "--hours", "20",
        "--enjoyment", "8", "--skill", "8", "--demand", "8", "--fit", "8", "--format", "json"
    ], text=True, capture_output=True)
    assert proc.returncode == 0
    assert json.loads(proc.stdout)["band"] in {"prime focus", "sharp", "soft edge", "bokeh candidate"}


def test_cli_bad_csv_returns_error(tmp_path):
    path = tmp_path / "bad.csv"
    path.write_text("name,revenue\nA,1\n")
    proc = subprocess.run([sys.executable, "-m", "diopter", "analyze", str(path)], text=True, capture_output=True)
    assert proc.returncode == 2
    assert "error" in proc.stderr
