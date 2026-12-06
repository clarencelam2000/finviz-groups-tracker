"""Tests for scripts/picks_store.py — monthly picks history (PICKS-CSV-SIZE, issue #455)."""
import csv
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import picks_store as ps  # noqa: E402

COLS = ["date", "list_category", "ticker", "Price"]


def _row(date, ticker, price="1", cat="leaders"):
    return {"date": date, "list_category": cat, "ticker": ticker, "Price": price}


def _write_legacy(path, rows, cols=COLS):
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=cols)
        w.writeheader()
        w.writerows(rows)


def test_month_of_and_path(tmp_path):
    assert ps.month_of("2026-12-04") == "2026-12"
    assert ps.month_path(tmp_path, "2026-12") == tmp_path / "picks_2026-12.csv"
    with pytest.raises(ValueError):
        ps.month_of("")
    with pytest.raises(ValueError):
        ps.month_of("12/04/2026")


def test_write_groups_rows_by_month_in_order(tmp_path):
    rows = [_row("2026-11-27", "A"), _row("2026-12-01", "B"), _row("2026-11-30", "C")]
    written = ps.write_history(tmp_path, rows, COLS)
    assert [p.name for p in written] == ["picks_2026-11.csv", "picks_2026-12.csv"]
    assert [r["ticker"] for r in ps.read_history_rows(tmp_path)] == ["A", "C", "B"]


def test_write_only_named_months(tmp_path):
    ps.write_history(tmp_path, [_row("2026-11-27", "A"), _row("2026-12-01", "B")], COLS)
    nov_before = (tmp_path / "picks_2026-11.csv").read_bytes()
    ps.write_history(tmp_path, [_row("2026-11-27", "CHANGED"), _row("2026-12-01", "B2")],
                     COLS, months={"2026-12"})
    assert (tmp_path / "picks_2026-11.csv").read_bytes() == nov_before
    assert [r["ticker"] for r in ps.read_history_rows(tmp_path)] == ["A", "B2"]


def test_named_month_with_no_rows_is_header_only_not_deleted(tmp_path):
    ps.write_history(tmp_path, [_row("2026-12-01", "B")], COLS)
    ps.write_history(tmp_path, [], COLS, months={"2026-12"})
    f = tmp_path / "picks_2026-12.csv"
    assert f.exists()
    assert ps.file_header(f) == COLS
    assert ps.read_history_rows(tmp_path) == []


def test_write_refuses_a_csv_path(tmp_path):
    # Passing the legacy file path must not silently create a directory named picks.csv.
    with pytest.raises(ValueError):
        ps.write_history(tmp_path / "picks.csv", [_row("2026-12-01", "B")], COLS)
    assert not (tmp_path / "picks.csv").exists()


def test_readers_accept_dir_file_or_missing(tmp_path):
    legacy = tmp_path / "picks.csv"
    _write_legacy(legacy, [_row("2026-12-01", "A")])
    assert [r["ticker"] for r in ps.read_history_rows(legacy)] == ["A"]
    assert ps.read_history_rows(tmp_path / "nope") == []
    assert ps.history_files(tmp_path / "nope") == []
    assert len(ps.load_history_df(tmp_path / "nope")) == 0


def test_history_files_ignores_other_files(tmp_path):
    ps.write_history(tmp_path, [_row("2026-12-01", "A")], COLS)
    (tmp_path / "notes.txt").write_text("x")
    (tmp_path / "picks_latest.csv").write_text("date\n")
    (tmp_path / "picks_2026-12.csv.tmp").write_text("date\n")
    assert [p.name for p in ps.history_files(tmp_path)] == ["picks_2026-12.csv"]


def test_load_df_usecols_tolerates_column_missing_from_old_month(tmp_path):
    ps.write_history(tmp_path, [_row("2026-11-27", "A")], COLS)
    new_cols = COLS + ["NewCol"]
    ps.write_history(tmp_path, [_row("2026-12-01", "B") | {"NewCol": "x"}], new_cols)
    df = ps.load_history_df(tmp_path, usecols=["date", "ticker", "NewCol"])
    assert list(df.columns) == ["date", "ticker", "NewCol"]
    assert list(df["ticker"]) == ["A", "B"]
    assert df["NewCol"].isna().tolist() == [True, False]


def test_load_df_header_only_files_gives_empty_frame(tmp_path):
    ps.write_history(tmp_path, [], COLS, months={"2026-12"})
    df = ps.load_history_df(tmp_path, usecols=["date", "ticker"])
    assert len(df) == 0
    assert list(df.columns) == ["date", "ticker"]
    assert len(ps.load_history_df(tmp_path)) == 0


def test_load_date_df_reads_only_that_month(tmp_path):
    ps.write_history(tmp_path, [_row("2026-11-27", "A"), _row("2026-12-01", "B"),
                                _row("2026-12-02", "C")], COLS)
    # Corrupt November: a one-day December lookup must never touch it.
    (tmp_path / "picks_2026-11.csv").write_text("garbage,\"unterminated\n")
    df = ps.load_date_df(tmp_path, "2026-12-01")
    assert list(df["ticker"]) == ["B"]
    assert len(ps.load_date_df(tmp_path, "2027-01-02")) == 0


def test_migrate_legacy_splits_and_deletes(tmp_path):
    legacy = tmp_path / "picks.csv"
    rows = [_row("2026-11-27", "A"), _row("2026-12-01", "B")]
    _write_legacy(legacy, rows)
    hist = tmp_path / "history"
    assert ps.migrate_legacy(legacy, hist) == 2
    assert not legacy.exists()
    assert [p.name for p in ps.history_files(hist)] == ["picks_2026-11.csv", "picks_2026-12.csv"]
    assert ps.read_history_rows(hist) == rows


def test_migrate_legacy_noop_when_absent(tmp_path):
    assert ps.migrate_legacy(tmp_path / "picks.csv", tmp_path / "history") == 0


def test_migrate_legacy_refuses_when_both_exist(tmp_path):
    legacy = tmp_path / "picks.csv"
    _write_legacy(legacy, [_row("2026-12-01", "A")])
    hist = tmp_path / "history"
    ps.write_history(hist, [_row("2026-11-27", "OLD")], COLS)
    with pytest.raises(ValueError):
        ps.migrate_legacy(legacy, hist)
    assert legacy.exists()  # nothing deleted


def test_bad_date_row_skipped_on_daily_path_but_raises_on_full_rewrite(tmp_path, capsys):
    rows = [{"date": "", "list_category": "x", "ticker": "BAD", "Price": "1"},
            _row("2026-12-01", "B")]
    ps.write_history(tmp_path, rows, COLS, months={"2026-12"})
    assert [r["ticker"] for r in ps.read_history_rows(tmp_path)] == ["B"]
    assert "skipped 1 row" in capsys.readouterr().err
    with pytest.raises(ValueError):
        ps.write_history(tmp_path / "full", rows, COLS)
