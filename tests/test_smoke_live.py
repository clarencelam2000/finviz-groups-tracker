"""Pure parts of scripts/smoke_live.py (the network and browser parts run only in CI)."""
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import smoke_live as sl  # noqa: E402


def test_positions_style_health_ok():
    assert sl.health_ok(200, '{"ok": true, "service": "finviz-positions"}')


def test_lookup_and_cron_style_health_ok():
    # review finding: these two workers answer status/kv_ok, not ok
    assert sl.health_ok(200, '{"status": "ok", "timestamp": "x", "kv_ok": true}')


def test_kv_failure_is_down():
    assert not sl.health_ok(200, '{"status": "ok", "kv_ok": false}')


def test_bad_status_or_body_is_down():
    assert not sl.health_ok(500, '{"ok": true}')
    assert not sl.health_ok(200, "not json")
    assert not sl.health_ok(200, "[]")
    assert not sl.health_ok(200, '{"ok": false}')


def test_intro_key_read_from_app():
    assert sl.intro_key("const INTRO_KEY = 'fvt_intro_seen_v9';") == "fvt_intro_seen_v9"
    assert sl.intro_key().startswith("fvt_intro_seen_")


def test_smoke_tabs_cover_the_legacy_row_and_open_it_first():
    # LEGACY-TAB: a click on a hidden legacy button times out and fails every after-merge check.
    root = Path(__file__).resolve().parent.parent
    html = (root / "docs" / "index.html").read_text(encoding="utf-8")
    legacy = re.findall(r'class="tab-btn legacy-btn[^"]*" data-tab="([a-z]+)"', html)
    assert len(legacy) == 4 and set(legacy) <= set(sl.TABS)
    src = (root / "scripts" / "smoke_live.py").read_text(encoding="utf-8")
    assert src.index('"#legacy-tab"') < src.index("page.locator(sel).first.click()")


def test_browser_check_blocks_the_service_worker():
    # #709: the app's own reload for a new version destroyed the page mid-check.
    assert 'service_workers="block"' in Path(sl.__file__).read_text(encoding="utf-8")
