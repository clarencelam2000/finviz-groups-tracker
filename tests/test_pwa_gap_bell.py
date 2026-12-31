"""GAP-SURFACES in the browser: Today's gap card and its bell. Review of #780: a second device must join the alert that's already on, not add another."""
import json
import re
from pathlib import Path

from playwright.sync_api import sync_playwright

from tests.static_server import route_data_locally
from tests.test_pwa_gap_today import CHECKS, STACK

ROOT = Path(__file__).resolve().parents[1]
CLOCK = "{ const D = Date, off = D.parse('2026-12-30T12:00:00Z') - D.now(); window.Date = class extends D { constructor(...a) { if (a.length) super(...a); else super(D.now() + off); } static now() { return D.now() + off; } }; }"
SCR = {"ttMin": 0, "tested": ["gapcalm"]}


def _bell(static_server, held, taps):
    """Bell text before and after `taps`, the scans kept on the device, and the writes sent to the server."""
    puts = []

    def server(r):
        if r.request.method == "PUT":
            puts.append(json.loads(r.request.post_data))
            return r.fulfill(json={"scan": {"alert": puts[-1]["alert"]}})
        return r.fulfill(json={"scans": held} if r.request.url.endswith("/scans") else {})
    with sync_playwright() as p:
        b = p.chromium.launch()
        page = b.new_page(viewport={"width": 390, "height": 844})
        route_data_locally(page)
        page.add_init_script(CLOCK + "localStorage.setItem('fvt_intro_seen_v3','true');localStorage.setItem('fv_pos_token','a.b.c');")
        page.route(re.compile(r"finviz-positions.*"), server)
        page.route("**/radar_waves.json", lambda r: r.fulfill(json={"schema": 14, "dates": ["2026-12-29"], "stack": {**STACK, "rules": {"ext_max_atr": 4}}}))
        page.route("**/gap_checks.json", lambda r: r.fulfill(json=CHECKS))
        page.on("dialog", lambda d: d.accept())
        page.goto(static_server(ROOT / "docs").url, wait_until="domcontentloaded")
        page.wait_for_selector(".gap-bell")
        page.wait_for_timeout(1200)
        out = [page.inner_text(".gap-bell")]
        for _ in range(taps):
            page.click(".gap-bell")
            page.wait_for_timeout(800)
            out.append(page.inner_text(".gap-bell"))
        kept = json.loads(page.evaluate("localStorage.getItem('fvt_leader_scans_v1')") or "[]")
        b.close()
    return out, kept, puts


def test_a_tap_saves_one_scan_and_switches_its_alert_on_then_off(static_server):
    text, kept, puts = _bell(static_server, [], 2)
    assert "Alert me" in text[0] and "Alerts on" in text[1] and "Alert me" in text[2]
    assert len(kept) == 1 and kept[0]["scr"]["tested"] == ["gapcalm"] and [x["alert"] for x in puts] == [True, False]


def test_another_devices_alert_shows_as_on_and_is_not_doubled(static_server):
    held = [{"id": "srv1", "name": "Gap trade, calm", "scr": SCR, "alert": True, "updated_at": "2026-12-29T12:00:00Z"}]
    text, kept, puts = _bell(static_server, held, 0)
    assert "Alerts on" in text[0] and [x["id"] for x in kept] == ["srv1"] and puts == []
