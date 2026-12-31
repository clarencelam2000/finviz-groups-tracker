// The gap trade around the open (GAP-NEAR-PUSH, 2026-12-30): one push at 9:20 with the names trading over their prior high, one at 9:35
// with those that opened over it. For the devices of whoever has the alert on for a saved scan of the gap trade's names (Today's bell).
//
// The names are the ones scripts/scan_alerts.js stored for that scan the evening before (saved_scans.last_syms), so the trade's rules stay
// in one place. Prior high and low come from the nightly radar file. Prices: the ticker-lookup worker's /ext, as src/levels.js.
// Each push belongs to one cron tick, so nothing needs remembering. A tick that fails is not repeated, but it says so: silence must only ever mean
// "no names". Facts only: price, prior high, prior low.
// Why these minutes: knowledge/gap-preopen-2026-12.md.

import { sendPush, listSubscriptionsForUser, pruneSubscriptionById } from "./push.js";
import { etDateStr } from "./time.js";
import { logSent } from "./marketPush.js";
import { etMinutes, prevSession, quotes, LEVEL_BASIS_TOL } from "./levels.js";

// Minutes past midnight ET. Each must be a tick of the cron in wrangler.toml (every 5 minutes, 13-21 UTC). 9:20 leaves time for an order at the open.
export const GAP_PRE_MIN = 9 * 60 + 20;
export const GAP_OPEN_MIN = 9 * 60 + 35;
// The scan switches that mean the gap trade (SCREEN_TESTED in docs/index.html). A scan that mixes in any other switch is left alone.
export const GAP_SCAN_KEYS = ["gapcalm", "gapbig"];
// Names spelled out in the push; the rest are counted.
export const GAP_NAMES_MAX = 6;
// The nightly file with each Top 30 stock's prior high (hi), low (lo) and close (c). TODO(D1): the branch name changes when the default branch is renamed.
export const GAP_LEVELS_URL = "https://raw.githubusercontent.com/clarencelam2000/finviz-groups-tracker/claude/elegant-babbage-hlxnfy/data/themes/radar_waves.json";
const LEVELS_TIMEOUT_MS = 10000;

const parse = (s, d) => {
  try {
    return JSON.parse(s) ?? d;
  } catch {
    return d;
  }
};
const px = (v) => (v >= 1 ? v.toFixed(2) : v.toFixed(4));

/** PURE. Is this saved scan the gap trade's names and nothing else? */
export function isGapScan(scr) {
  const t = scr && scr.tested;
  return Array.isArray(t) && t.length > 0 && t.every((k) => GAP_SCAN_KEYS.includes(k));
}

/** PURE. The names over their prior high: [{t, px, hi, lo, by}], furthest over first. `opened`: by the opening price, else by the last pre-market price. */
export function overHigh(syms, levels, Q, today, opened) {
  const out = [];
  for (const t of syms) {
    const l = levels[t], q = Q[t];
    if (!l || !(l.hi > l.lo) || !(l.lo > 0) || !(l.c > 0) || !q || q.date !== today || !(q.prevClose > 0)) continue;
    if (Math.abs(l.c / q.prevClose - 1) > LEVEL_BASIS_TOL) continue; // a split overnight: the levels are from before it
    const p = opened ? q.reg && q.reg.open : q.pre && q.pre.last;
    if (p > l.hi) out.push({ t, px: p, hi: l.hi, lo: l.lo, by: p / l.hi - 1 });
  }
  return out.sort((a, b) => b.by - a.by);
}

/** PURE. The push for a check that couldn't be done. why: "list" | "levels" | "prices". */
export function buildGapFailPayload(why, opened, today) {
  const what = { list: "last night's list didn't arrive", levels: "the prior highs didn't load", prices: "no price loaded" }[why];
  return JSON.stringify({ title: `Gap trade: ${opened ? "opening" : "pre-market"} check failed`, body: `Not checked: ${what}. See Watchlist, Picks live.`, tag: `finviz-gap-${today}-${opened ? "open" : "pre"}`, url: "#today" });
}

/** PURE. One push for one user. missing = names with no usable price. */
export function buildGapPushPayload(items, opened, today, missing = 0) {
  const n = items.length, more = n - GAP_NAMES_MAX;
  const line = (x) => `${x.t} ${opened ? "opened" : "at"} ${px(x.px)}, over ${px(x.hi)} (prior low ${px(x.lo)})`;
  return JSON.stringify({
    title: opened ? `Gap trade: ${n} opened over the prior high` : `Gap trade: ${n} over the prior high before the open`,
    body: items.slice(0, GAP_NAMES_MAX).map(line).join("; ") + (more > 0 ? `; +${more} more` : "") + (missing ? `. No price: ${missing}` : ""),
    tag: `finviz-gap-${today}-${opened ? "open" : "pre"}`,
    url: "#today",
  });
}

/** One run. Never throws on a price, file or push failure. */
export async function gapRun(db, { lookup, vapid, now = new Date(), sendPushFn = sendPush, fetchFn = fetch }) {
  const out = { names: 0, over: 0, pushed: 0 };
  const { mins, weekend } = etMinutes(now);
  if (weekend || (mins !== GAP_PRE_MIN && mins !== GAP_OPEN_MIN) || !vapid || !lookup) return { ...out, idle: true };
  const opened = mins === GAP_OPEN_MIN, today = etDateStr(now), eve = prevSession(today);

  const { results } = await db
    .prepare(`SELECT user_id, scr_json, last_date, last_syms FROM saved_scans WHERE alert = 1 AND deleted_at IS NULL AND last_date IS NOT NULL`)
    .all();
  const byUser = new Map(), stale = new Set(); // stale: the bell is on, but the last evening's run left no list
  for (const r of results ?? []) {
    if (!isGapScan(parse(r.scr_json, {}))) continue;
    if (r.last_date !== eve) {
      if (r.last_date < eve) stale.add(r.user_id);
      continue;
    }
    const syms = parse(r.last_syms, []);
    if (!byUser.has(r.user_id)) byUser.set(r.user_id, new Set());
    for (const s of Array.isArray(syms) ? syms : []) byUser.get(r.user_id).add(s);
  }
  const subs = new Map();
  for (const u of new Set([...byUser.keys(), ...stale])) subs.set(u, await listSubscriptionsForUser(db, u));
  const tell = async (u, payload) => {
    let any = false;
    for (const sub of subs.get(u)) {
      try {
        const res = await sendPushFn(sub, vapid, payload);
        if (res && res.gone) await pruneSubscriptionById(db, sub.id);
        else if (res && res.ok) any = true;
      } catch {
        // best effort: next device
      }
    }
    if (!any) return;
    out.pushed++;
    try {
      await logSent(db, u, today, "gap_push_sent", now); // read by the Alerts page only; a tick is never repeated
    } catch {
      // the push went out: a lost marker only leaves the page's "last" date older
    }
  };
  const failed = async (why, who) => {
    out.failed = why;
    for (const u of who) await tell(u, buildGapFailPayload(why, opened, today));
  };
  if (stale.size && !opened) await failed("list", [...stale].filter((u) => !byUser.has(u))); // once a morning
  const users = [...byUser.keys()].filter((u) => byUser.get(u).size && subs.get(u).length);
  const names = [...new Set(users.flatMap((u) => [...byUser.get(u)]))];
  out.names = names.length;
  if (!names.length) return out;

  let levels = {};
  try {
    const res = await fetchFn(GAP_LEVELS_URL, { signal: AbortSignal.timeout(LEVELS_TIMEOUT_MS) });
    const s = ((await res.json()) || {}).stack;
    if (s && s.date === eve) levels = s.names || {};
  } catch {
    // told below
  }
  const known = names.filter((t) => levels[t]);
  if (!known.length) {
    await failed("levels", users);
    return out;
  }
  const Q = await quotes(lookup, known);
  // Usable = today's quote on the same price basis as the stored levels (LEVEL_BASIS_TOL catches a split).
  const usable = new Set(known.filter((t) => Q[t] && !Q[t].error && Q[t].date === today && Math.abs(levels[t].c / Q[t].prevClose - 1) <= LEVEL_BASIS_TOL));
  out.usable = usable.size;
  if (!usable.size) {
    await failed("prices", users);
    return out;
  }

  for (const u of users) {
    const items = overHigh([...byUser.get(u)], levels, Q, today, opened);
    out.over += items.length;
    if (!items.length) continue;
    await tell(u, buildGapPushPayload(items, opened, today, [...byUser.get(u)].filter((t) => !usable.has(t)).length));
  }
  return out;
}
