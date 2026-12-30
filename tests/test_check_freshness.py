"""Tests for scripts/check_freshness.py (FRESHNESS) and the scoreboard's stale-archive guard."""
import json
import sys
from datetime import date, datetime, time
from pathlib import Path
from zoneinfo import ZoneInfo

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))

import check_freshness as cf  # noqa: E402
from bars_scoreboard import stale_archive_message  # noqa: E402

ET = ZoneInfo("America/New_York")
ROOT = Path(__file__).resolve().parent.parent


def et(s):
    return datetime.fromisoformat(s).replace(tzinfo=ET)


def test_expected_session_before_and_after_ready_by():
    ready = time(21, 0)
    assert cf.expected_session(et("2026-12-14T20:59"), ready) == date(2026, 12, 11)  # Mon before: Fri
    assert cf.expected_session(et("2026-12-14T21:00"), ready) == date(2026, 12, 14)
    assert cf.expected_session(et("2026-12-13T12:00"), ready) == date(2026, 12, 11)  # Sunday


def test_expected_session_skips_holiday():
    # 2026-11-26 Thanksgiving: the day after, before ready-by, expects Wed 11-25
    assert cf.expected_session(et("2026-11-27T09:00"), time(21, 0)) == date(2026, 11, 25)
    assert cf.expected_session(et("2026-11-26T23:00"), time(21, 0)) == date(2026, 11, 25)


def test_sessions_between_counts_trading_days_only():
    assert cf.sessions_between(date(2026, 12, 14), date(2026, 12, 14)) == 0
    assert cf.sessions_between(date(2026, 12, 11), date(2026, 12, 14)) == 1  # weekend skipped
    assert cf.sessions_between(date(2026, 11, 3), date(2026, 11, 5)) == 2


def test_bars_week_due_monday_morning():
    ready = time(8, 0)
    assert cf.expected_bars_week(et("2026-12-13T01:00"), ready) == date(2026, 11, 30)  # Sun: prior wk ok
    assert cf.expected_bars_week(et("2026-12-14T07:59"), ready) == date(2026, 11, 30)
    assert cf.expected_bars_week(et("2026-12-14T08:00"), ready) == date(2026, 12, 7)
    assert cf.expected_bars_week(et("2026-12-16T12:00"), ready) == date(2026, 12, 7)


def test_last_completed_week():
    assert cf.last_completed_week(date(2026, 12, 11)) == date(2026, 11, 30)  # Fri: Fri not archived yet
    for d in (12, 13, 14, 17):
        assert cf.last_completed_week(date(2026, 12, d)) == date(2026, 12, 7)


def _store_tree(tmp_path, picks_date, ai_date):
    (tmp_path / "data/picks").mkdir(parents=True)
    (tmp_path / "data/picks/picks_latest.csv").write_text(f"date,ticker\n{picks_date},AAA\n{picks_date},BBB\n")
    (tmp_path / "data/ai").mkdir()
    (tmp_path / f"data/ai/{ai_date}.json").write_text("{}")
    (tmp_path / "data/themes").mkdir()
    (tmp_path / "data/themes/radar_recent.json").write_text(json.dumps({"dates": ["2026-12-10", picks_date]}))
    return [s for s in cf.STORES if s.name in ("picks", "ai", "radar")]


def test_check_stores_flags_only_the_old_one(tmp_path):
    stores = _store_tree(tmp_path, "2026-12-14", "2026-12-11")
    res = {r.name: r for r in cf.check_stores(tmp_path, et("2026-12-14T23:00"), stores)}
    assert not res["picks"].stale and not res["radar"].stale
    assert res["ai"].stale and res["ai"].behind == 1
    assert "1 session(s) behind" in cf.error_line(res["ai"])


def test_check_stores_missing_and_skip(tmp_path):
    stores = _store_tree(tmp_path, "2026-12-14", "2026-12-14")
    (tmp_path / "data/picks/picks_latest.csv").unlink()
    res = {r.name: r for r in cf.check_stores(tmp_path, et("2026-12-14T23:00"), stores, skip=frozenset({"ai"}))}
    assert "ai" not in res
    assert res["picks"].stale and res["picks"].behind is None and "missing" in res["picks"].note


def test_benchmark_reads_spy_rows_only(tmp_path):
    p = tmp_path / "b.csv"
    p.write_text("date,ticker\n2026-12-11,SPY\n2026-12-14,QQQ\n")
    assert cf.newest_csv_date(p, where=("ticker", "SPY")) == date(2026, 12, 11)


def test_scoreboard_refuses_archive_missing_last_week():
    # 2026-12-13: routine ran before the late Saturday archive; bars ended Dec 4
    msg = stale_archive_message("2026-12-04", "2026-12-13")
    assert msg and "week of 2026-12-07" in msg
    assert stale_archive_message("2026-12-11", "2026-12-13") is None
    # a Friday holiday week (Good Friday 2027-03-26): Thursday's bars are enough
    assert stale_archive_message("2027-03-25", "2027-03-28") is None


def test_repo_stores_are_known_paths():
    root = Path(__file__).resolve().parent.parent
    for s in cf.STORES:
        assert (root / s.path).exists(), f"{s.name}: {s.path} not in the repo"


# --- review follow-ups (2026-12-15) ---------------------------------------------------
import gzip  # noqa: E402
import subprocess  # noqa: E402



def _bars_repo(tmp_path, files):
    """A throwaway git repo whose HEAD holds `files` {path: csv text} as gzip week files."""
    repo = tmp_path / "bars"
    repo.mkdir()
    git = ["git", "-C", str(repo), "-c", "user.email=t@t", "-c", "user.name=t"]
    subprocess.run(git + ["init", "-q"], check=True)
    for name, text in files.items():
        p = repo / name
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(gzip.compress(text.encode()))
    subprocess.run(git + ["add", "."], check=True)
    subprocess.run(git + ["commit", "-qm", "bars"], check=True)
    return repo


def test_bars_date_walks_back_past_an_empty_week(tmp_path):
    repo = _bars_repo(tmp_path, {
        "30m/2026/2026-W49.csv.gz": "ticker,ts_et\nSPY,2026-12-04 15:30\n",
        "30m/2026/2026-W50.csv.gz": "ticker,ts_et\n",        # headers only
    })
    assert cf.newest_bars_date(repo, "HEAD") == date(2026, 12, 4)


def test_bars_date_reads_same_week_rerun_file(tmp_path):
    repo = _bars_repo(tmp_path, {
        "30m/2026/2026-W50.csv.gz": "ticker,ts_et\nSPY,2026-12-09 15:30\n",
        "30m/2026/2026-W50-2.csv.gz": "ticker,ts_et\nSPY,2026-12-11 15:30\n",
        "5m/2026/2026-W51.csv.gz": "ticker,ts_et\nSPY,2026-12-15 10:00\n",  # other folder ignored
    })
    assert cf.newest_bars_date(repo, "HEAD") == date(2026, 12, 11)


def test_bars_git_error_is_a_check_error_not_stale(tmp_path, monkeypatch):
    repo = _bars_repo(tmp_path, {"30m/2026/2026-W50.csv.gz": "ticker,ts_et\nSPY,2026-12-11 15:30\n"})

    def boom(*a, **k):
        raise subprocess.CalledProcessError(128, "git show")
    monkeypatch.setattr(cf, "newest_bars_date", boom)
    r = cf.check_bars(repo, et("2026-12-16T12:00"), "HEAD")
    assert r.error and not r.stale


def test_exit_codes_stale_vs_check_error(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(cf, "check_stores", lambda *a, **k: [])
    monkeypatch.setattr(cf, "check_bars", lambda *a, **k: cf.Result(
        "bars_30m", "30-minute bar archive (weekly)", None, None, None, "bad ref", error=True))
    assert cf.main(["--root", str(tmp_path)]) == cf.EXIT_CHECK_ERROR
    stale = cf.Result("picks", "daily picks", date(2026, 12, 10), date(2026, 12, 11), 1)
    monkeypatch.setattr(cf, "check_stores", lambda *a, **k: [stale])
    assert cf.main(["--root", str(tmp_path)]) == cf.EXIT_STALE  # stale wins over a check error


def test_crash_exits_check_error(monkeypatch, capsys):
    def boom(argv=None):
        raise RuntimeError("bug")
    monkeypatch.setattr(cf, "main", boom)
    assert cf.run([]) == cf.EXIT_CHECK_ERROR
    assert "crashed" in capsys.readouterr().out


def test_holidays_need_no_third_party_imports():
    # market_calendar must stay stdlib-only so the holiday table can't silently vanish
    out = subprocess.run([sys.executable, "-I", "-S", "-c",
                          "import sys; sys.path.insert(0, 'scripts'); import market_calendar as m; "
                          "print('2026-12-25' in m.NYSE_HOLIDAYS)"],
                         capture_output=True, text=True, cwd=Path(__file__).resolve().parent.parent)
    assert out.stdout.strip() == "True", out.stderr
    assert "2026-12-25" in cf._holidays()


def test_every_store_reader_gives_a_date():
    """FRESH-READER (2026-12-29): one reader returned text, so the whole stale-data check crashed for a day."""
    for s in cf.STORES:
        if (ROOT / s.path).exists():
            assert isinstance(s.read(ROOT), (date, type(None))), s.name


def test_a_reader_that_gives_text_is_one_error_not_a_crash(tmp_path):
    (tmp_path / "x").write_text("")
    bad = cf.STORES[0].__class__("bad", "Bad store", cf.STORES[0].ready_by, lambda r: "2026-12-29", "x")
    [r] = cf.check_stores(tmp_path, et("2026-12-29T21:00"), [bad])
    assert r.stale and "not a date" in r.note
