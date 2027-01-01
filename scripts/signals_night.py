"""What turned on tonight, for every stock and every tested edge (SIGNAL-NEAR-ALERT, owner yes 2026-12-31).

Opens the app itself (docs/index.html, headless Chromium) on the data files in this checkout and asks its own SIGNALS list which stocks are on
an edge tonight, so there is no second copy of any rule. Compared with the evenings before, that gives what is NEW tonight. Two readers
(the second push, MARKET-PUSH, is market_switch(): worker-positions/src/marketPush.js):
  data/themes/signals_night.json  DERIVED, public market data: the app marks new names on Today and on an edge's page.
  POST /signals/night             the finviz-positions worker picks out what the owner holds or watches and sends one push
                                  (worker-positions/src/signalPush.js). The whole market's list goes in; private names never come out.

New = on tonight with its entry still to come or just in, and not on in the FRESH_SESSIONS sessions before. An edge's first evening on file is a
baseline: nothing is new. An edge whose file, or the Live edges list, didn't build tonight is left out: nothing is lost, its new names come the next evening.

Usage: python scripts/signals_night.py            build the file (theme_breadth.yml, after every list it reads)
       python scripts/signals_night.py --post     send it to the worker (after the commit). Env POSITIONS_API, POSITIONS_INGEST_TOKEN.
       python scripts/signals_night.py --replay N rebuild from the last N evenings' committed files (first run, or after a gap)
"""
from __future__ import annotations

import argparse
import functools
import http.server
import json
import os
import re
import subprocess
import sys
import tempfile
import threading
import urllib.request
from pathlib import Path
from urllib.parse import unquote, urlparse

sys.path.insert(0, str(Path(__file__).resolve().parent))
from market_calendar import NYSE_HOLIDAYS  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
OUT = "data/themes/signals_night.json"
SCHEMA = 1
# FRESH_SESSIONS: a stock that was on the same edge within this many sessions isn't new again. Ours: the study's turn-on window
# (knowledge/close-names-2026-12.md); it also stops a stock that flickers over a limit from alerting every other night.
FRESH_SESSIONS = 5
# How long the app may take to load its files in the headless browser.
LOAD_TIMEOUT_MS = 60000
# The files the app needs for its edges. Used by --replay only; tonight's run reads the checkout.
REPLAY_PATHS = ["data/themes", "data/research", "data/picks", "data/market"]

READ_JS = """() => {
  const T = window.__sigTest(), d = T.state.radarData, ids = Object.keys(SIGNALS).filter(k => SIGNALS[k].role === 'entry'), board = (T.state.edgeBoard || {}).date === d.dates[d.dates.length - 1];
  const out = { date: d.dates[d.dates.length - 1], built: [], edges: {}, on: {}, past: {}, near: {}, qqq: null, turn: null, tested: T.market() };
  ids.forEach(k => { out.edges[k] = SIGNALS[k].name; });
  const built = new Set();
  Object.keys(d.names).forEach(t => {
    const x = sigCtx(t);
    if (!x) return;
    if (!out.qqq && x.gc && x.gc.qqq) { out.qqq = { below: x.gc.qqq.below, zone: !!x.gc.qqq.zone }; out.turn = x.gc.trend ? x.gc.trend.state === 'turn' : null; }
    sigAll(x).forEach(r => {
      if (!out.edges[r.id] || r.s === 'none') return;
      // Without tonight's Live edges list (edge_board.py failed) the app can't tell a new name from one past its entry: leave those edges out.
      if (!board && SIGNALS[r.id].edges.some(e => e !== 'gs')) return;
      built.add(r.id);
      if (r.role !== 'entry') return;
      if (r.s === 'on') { if (r.past) (out.past[r.id] = out.past[r.id] || []).push(t); else (out.on[r.id] = out.on[r.id] || {})[t] = r.go || (r.in ? `entry came: ${r.in}` : r.now); }
      else if (r.s === 'near') (out.near[r.id] = out.near[r.id] || {})[t] = r.odds ? r.odds.p : 0;
    });
  });
  out.built = [...built].sort();
  return out;
}"""


class NoEdges(RuntimeError):
    pass


def sessions_between(a: str, b: str) -> int:
    """PURE. Trading sessions from date a to date b (0 when equal)."""
    from datetime import date, timedelta
    d, end, n = date.fromisoformat(a), date.fromisoformat(b), 0
    hol = {str(h) for h in NYSE_HOLIDAYS}
    while d < end:
        d += timedelta(days=1)
        n += d.weekday() < 5 and str(d) not in hol
    return n


def fold(prev: dict | None, now: dict) -> dict:
    """PURE. Tonight's reading + the stored file → the new file. A rerun on the same date gives the same answer.

    last  {edge: {ticker: last evening it was on, before tonight}}   built  {edge: last evening before tonight it was read}
    """
    date = now["date"]
    if prev and prev["date"] > date:
        raise ValueError(f"stored file is from {prev['date']}, newer than {date}")
    last, built, was = {}, {}, {}
    told = None          # the side of the 4-15% zone he was last told (or the first one on file), as of the evening before
    before, turn_last = None, None   # the market the evening before; last evening the Nasdaq was back over a falling 50-day
    if prev and prev["date"] == date:
        last, built, was = prev["last"], prev["built"], prev["was_near"]
        before, turn_last, told = prev.get("before"), prev.get("turn_last"), prev.get("told")
    elif prev:
        last = {e: dict(v) for e, v in prev["last"].items()}
        for e, names in prev["on"].items():
            last.setdefault(e, {}).update({t: prev["date"] for t in names})
        for e, names in prev["past"].items():
            last.setdefault(e, {}).update({t: prev["date"] for t in names})
        last = {e: k for e, v in last.items() if (k := {t: d for t, d in v.items() if sessions_between(d, date) <= FRESH_SESSIONS})}
        built = {**prev["built"], **{e: prev["date"] for e in prev["read"]}}
        was = prev["near"] if sessions_between(prev["date"], date) == 1 else {}
        before = {"zone": prev["qqq"]["zone"] if prev.get("qqq") else None, "turn": prev.get("turn")} if sessions_between(prev["date"], date) == 1 else None
        side = prev["qqq"]["zone"] if prev.get("qqq") else None
        told = side if prev.get("told") is None or zone_switched(prev) else prev["told"]
        turn_last = prev["date"] if prev.get("turn") else prev.get("turn_last")
    new = {}
    for e, names in now["on"].items():
        # Read too long ago, the stored evenings can't say what is new.
        if e in built and sessions_between(built[e], date) <= FRESH_SESSIONS:
            fresh = [t for t in sorted(names) if t not in last.get(e, {})]
            if fresh:
                new[e] = {t: (was.get(e) or {}).get(t) for t in fresh}
    return {"schema": SCHEMA, "date": date, "edges": now["edges"], "qqq": now["qqq"], "new": new, "on": now["on"], "past": now["past"], "near": now["near"],
            "read": now["built"], "built": built, "last": last, "was_near": was,
            "turn": now.get("turn"), "tested": now.get("tested"), "before": before, "turn_last": turn_last, "told": told}


def zone_switched(f: dict) -> bool:
    """PURE. The Nasdaq's second close in a row on the other side of its 4-15% zone than he was last told. One close was too jumpy: 41 switches
    in 2026 and 187 in 9 years, against 23 and 107 with two (QQQ to 2026-12-30), for 6% of days out of step."""
    q, b = f.get("qqq"), f.get("before")
    return bool(q and b and f.get("told") is not None and b["zone"] == q["zone"] != f["told"])


def market_switch(f: dict) -> dict | None:
    """PURE. The push for an evening the market read switched (MARKET-PUSH): the Nasdaq entered or left its 4-15% zone (zone_switched), or closed back over a
    falling 50-day it hadn't been over for FRESH_SESSIONS. {title, body}, or None. The results are the app's own constants, read with the file."""
    q, b, t = f.get("qqq"), f.get("before"), f.get("tested")
    if not q or not b or not t:
        return None
    r = lambda v: f"{'+' if v >= 0 else '−'}{abs(v):.2f}R"  # noqa: E731
    title, body = None, []
    if zone_switched(f):
        title = f"Nasdaq {'is in' if q['zone'] else 'left'} the 4–15% zone: {q['below']:.1f}% below its high"
        here, there = (t["zone"]["on"], t["zone"]["off"]) if q["zone"] else (t["zone"]["off"], t["zone"]["on"])
        body.append(f"Second close in a row. Since 2018 the tested edges made {r(here)} a trade {'in' if q['zone'] else 'outside'} it, {r(there)} {'outside' if q['zone'] else 'in it'}.")
    seen = f.get("turn_last")
    if f.get("turn") and b["turn"] is False and not (seen and sessions_between(seen, f["date"]) <= FRESH_SESSIONS):
        title = title or "Nasdaq closed back over its falling 50-day"
        body.append(f"{'Also back over its falling 50-day: the' if len(body) else 'The'} gap trade made {r(t['turn']['on'])} on such evenings, {r(t['turn']['off'])} on the rest.")
    return {"title": title, "body": " ".join(body)} if title else None


def payload(f: dict) -> dict:
    """PURE. What the worker gets: one row per new name and edge. close = its odds the evening before (0 = close, no number; null = it wasn't close)."""
    return {"date": f["date"], "qqq": f["qqq"], "market": market_switch(f), "items": [{"t": t, "edge": f["edges"][e], "text": str(f["on"][e][t])[:160], "close": c} for e, v in sorted(f["new"].items()) for t, c in v.items()]}


def read_app(data_root: Path, today: str | None = None) -> dict:
    """The app's own reading of the files under data_root. today: pretend it is the evening of that date (replays)."""
    from playwright.sync_api import sync_playwright

    class Quiet(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a):
            pass

    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Quiet, directory=str(ROOT / "docs")))
    threading.Thread(target=srv.serve_forever, daemon=True).start()

    def data(route):
        f = data_root / "data" / unquote(urlparse(route.request.url).path.split("/data/")[-1])
        route.fulfill(path=str(f)) if f.is_file() else route.fulfill(status=404, body="")

    try:
        with sync_playwright() as p:
            b = p.chromium.launch()
            page = b.new_page()
            page.set_default_timeout(LOAD_TIMEOUT_MS)
            errors: list[str] = []
            page.on("pageerror", lambda e: errors.append(str(e)))
            page.route(re.compile(r"^https?://(?!127\.0\.0\.1)"), lambda r: r.abort())
            page.route("**/raw.githubusercontent.com/clarencelam2000/**", data)
            page.add_init_script("try { localStorage.setItem('fvt_intro_seen_v3', 'true'); } catch (e) {}")
            if today:
                page.add_init_script(f"{{ const D = Date, off = D.parse('{today}T23:30:00Z') - D.now(); window.Date = class extends D {{ constructor(...a) {{ a.length ? super(...a) : super(D.now() + off); }} static now() {{ return D.now() + off; }} }}; }}")
            page.goto(f"http://127.0.0.1:{srv.server_address[1]}/", wait_until="domcontentloaded")
            page.wait_for_function("() => window.__sigTest && window.SIGNALS")
            page.evaluate("() => window.__sigTest().loadSignals()")
            page.wait_for_function("() => window.__sigTest().state.radarData")
            out = page.evaluate(READ_JS)
            b.close()
    finally:
        srv.shutdown()
    if errors:
        raise RuntimeError(f"the app threw: {errors[0]}")
    if not out["built"] or not (out["on"] or out["near"]):
        raise NoEdges("the app read no edge at all")
    return out


def replay(n: int) -> dict | None:
    """The stored file as it would be had this run on each of the last n evenings before the newest one (their last committed data)."""
    git = functools.partial(subprocess.run, cwd=ROOT, capture_output=True, check=True)
    newest = json.loads((ROOT / "data/themes/radar_waves.json").read_text())["dates"][-1]
    seen: dict[str, str] = {}
    for sha in git(["git", "log", "--format=%H", "-60", "--", "data/themes/radar_waves.json"], text=True).stdout.split():
        d = json.loads(git(["git", "show", f"{sha}:data/themes/radar_waves.json"]).stdout)["dates"][-1]
        if d < newest:
            seen.setdefault(d, sha)
        if len(seen) > n:
            break
    out = None
    for d in sorted(seen)[-n:]:
        with tempfile.TemporaryDirectory() as tmp:
            there = git(["git", "ls-tree", "--name-only", seen[d], *REPLAY_PATHS], text=True).stdout.split()   # data/market is newer than the rest
            tar = git(["git", "archive", seen[d], *there]).stdout
            subprocess.run(["tar", "-x", "-C", tmp], input=tar, check=True)
            try:
                out = fold(out, read_app(Path(tmp), d))
            except NoEdges:   # from before the app had these lists
                print(f"{d}: nothing to read")
                continue
        print(f"{d}: {say(out)}")
    return out


def say(f: dict) -> str:
    return "; ".join(f"{e} {len(f['on'].get(e, {}))} on, {len(f['new'].get(e, {}))} new" for e in f["read"])


def post(f: dict) -> None:
    api, token = (os.environ.get("POSITIONS_API") or "").rstrip("/"), os.environ.get("POSITIONS_INGEST_TOKEN") or ""
    if not api or not token:
        sys.exit("signals_night: POSITIONS_API and POSITIONS_INGEST_TOKEN must be set")
    req = urllib.request.Request(f"{api}/signals/night", data=json.dumps(payload(f)).encode(), method="POST",
                                 headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json", "User-Agent": "finviz-groups-tracker"})
    with urllib.request.urlopen(req, timeout=30) as r:
        r.read()
    # Not the answer: this log is public, and how many of the names are the owner's is not.
    print(f"signals_night: sent {len(payload(f)['items'])} new names for {f['date']}")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--post", action="store_true")
    ap.add_argument("--replay", type=int, default=0)
    a = ap.parse_args()
    out = ROOT / OUT
    if a.post:
        return post(json.loads(out.read_text()))
    prev = replay(a.replay) if a.replay else json.loads(out.read_text()) if out.is_file() else None
    f = fold(prev, read_app(ROOT))
    out.write_text(json.dumps(f, separators=(",", ":"), ensure_ascii=False) + "\n")
    print(f"{f['date']}: {say(f)}")


if __name__ == "__main__":
    main()
