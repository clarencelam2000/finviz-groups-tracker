"""TimesFM rounds 1-4 (knowledge/timesfm-2026-12.md): the committed small
results parse, the headline dose shapes are as the doc states, and the
scripts the doc names exist. Forecast caches are regenerated on a VM
(scripts/timesfm/README.md), so this guards the saved evidence, not a rerun."""
import csv
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RES = ROOT / "knowledge" / "timesfm"


def _load(name):
    return json.loads((RES / name).read_text())


def test_summary_jsons_parse_and_check_figures():
    s1 = _load("summary_round1.json")
    assert s1["n_rows"] == 18600 and s1["n_monthly_origins"] == 83
    assert abs(s1["ic_all_monthly"]["tf_rs_fc20"]["mean_ic"] - 0.0256) < 1e-9
    assert abs(s1["vol20_qlike"]["timesfm_width"] - 0.5515) < 1e-9
    s2 = _load("summary_round2.json")  # salvaged: truncated tail removed
    assert len(s2) >= 40
    s3 = _load("summary_round3.json")
    assert s3["market_features_count"] == 291
    assert s3["setup_plain"]["leader_break_ur"]["n"] == 7224
    assert abs(s3["setup_plain"]["leader_break_ur"]["r"] - 0.275) < 1e-9
    assert s3["sizing"]["flat025"]["mar"] == 0.96
    assert s3["sizing"]["pessimism_q10_steep1.0"]["mar"] == 1.36


def test_headline_dose_shapes():
    cons = _load("consistency_round2.json")
    q10 = cons["event_q10->R"]["means"]  # scared-model: falls step by step
    assert q10 == sorted(q10, reverse=True) and q10[0] > 0.7 > q10[-1]
    width = cons["event_width->R"]["means"]  # fan width: climbs step by step
    assert width == sorted(width) and width[-1] > 0.6 > width[0]
    rows = list(csv.DictReader((RES / "dose_tables.csv").open()))
    assert len(rows) >= 100


def test_scripts_and_card_exist():
    for rel in [
        "scripts/timesfm/README.md",
        "scripts/timesfm/round1/run_pilot_vm.py",
        "scripts/timesfm/round2/run_round2_vm.py",
        "scripts/timesfm/round3/run_round3_vm.py",
        "scripts/timesfm/round3/analyze_round3.py",
        "knowledge/timesfm/dose_curves.png",
        "knowledge/timesfm/tonight_card_2026-12-18.csv",
        "knowledge/timesfm/feature_defs_round3.json",
    ]:
        assert (ROOT / rel).exists(), rel
    card = list(csv.DictReader((RES / "tonight_card_2026-12-18.csv").open()))
    assert len(card) == 275


def test_round4_summary_and_doses():
    s4 = _load("summary_round4.json")
    assert s4["market_feature_count"] == 322
    assert s4["tonight_n"] == 300
    assert s4["setup_plain"]["leader15_e6pdh"]["n"] == 4377
    assert s4["setup_plain"]["leader15_e6pdh"]["years_pos"] == 9
    width5 = s4["midtrade"]["leader15_plus5"]["width_dose_remain"]
    assert width5["dose"] == sorted(width5["dose"])  # monotonic climb
    assert width5["shuffle_share"] == 0.0 and width5["n"] == 891
    assert abs(width5["dose"][0] - -3.758) < 1e-9
    assert abs(width5["dose"][-1] - 0.218) < 1e-9
    rows = list(csv.DictReader((RES / "dose_tables_round4.csv").open()))
    assert len(rows) == 106
    card = list(csv.DictReader(
        (RES / "tonight_card_round4_2026-12-18.csv").open()))
    assert len(card) == 300 and card[0]["ticker"] == "AMN"
    for rel in [
        "knowledge/timesfm-round4-2026-12.md",
        "scripts/timesfm/round4/run_round4_vm.py",
        "scripts/timesfm/round4/analyze_round4.py",
        "knowledge/timesfm/dose_curves_round4.png",
        "knowledge/timesfm/example_stock_charts_round4.png",
        "knowledge/timesfm/feature_defs_round4.json",
    ]:
        assert (ROOT / rel).exists(), rel


def test_round1_deep_dive_and_manifest():
    doc = ROOT / "knowledge" / "timesfm-round1-2026-12.md"
    assert doc.exists()
    text = doc.read_text()
    assert len(text.split()) >= 10000  # >=10x the 1,005-word original
    assert "85c7bee2a91ad2ff92958f9e8dba6eb7c3ce75ee3f4caed0d0432704a69540a5" in text
    manifest = (RES / "sha256_round1.txt").read_text()
    assert manifest.count("\n") >= 23


def test_round2_deep_dive_and_manifest():
    doc = ROOT / "knowledge" / "timesfm-round2-2026-12.md"
    assert doc.exists()
    text = doc.read_text()
    assert len(text.split()) >= 15000  # >=10x the 1,167-word chat pitch
    assert "d06b8da5ffec7257d7c0f701cf9ed5a8e10ef83a20d659a6ed3d3795caf8f64b" in text
    assert "+0.828R" in text  # corrected 3-greens slice, was +0.94R
    manifest = (RES / "sha256_round2.txt").read_text()
    assert manifest.count("\n") >= 28


def test_round3_deep_dive_and_manifests():
    doc = ROOT / "knowledge" / "timesfm-round3-2026-12.md"
    assert doc.exists()
    text = doc.read_text()
    assert len(text.split()) >= 15000  # super-detailed vs 3,077-word README
    # setups_with_forecasts.csv.gz frozen on research-data timesfm/round3/
    assert "9165f9a92853f9f3af977b222314a7bbcd710ca8b55eba93c74a42c6b92c120c" in text
    assert "full-sample dose ranks" in text  # sizing correction disclosed
    manifest3 = (RES / "sha256_round3.txt").read_text()
    assert manifest3.count("\n") >= 27
    manifest4 = (RES / "sha256_round4.txt").read_text()
    assert manifest4.count("\n") >= 47
    # setups_with_forecasts4.csv.gz frozen on research-data timesfm/round4/
    assert "3308e2cfcbafa70ede96907015b5bca8f06574f859adbb2bd957db3c0b103069" in manifest4
