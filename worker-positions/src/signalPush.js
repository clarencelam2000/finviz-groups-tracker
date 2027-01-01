// "One of yours turned on" (SIGNAL-NEAR-ALERT, owner yes 2026-12-31): one push, the evening a stock the owner holds or watches turns on a tested edge.
//
// scripts/signals_night.py posts every stock in the market that is NEW on an edge tonight (public data, worked out by the app's own code).
// This matches it with open positions and active watches here, so no private name leaves the worker, and says so in no log or answer beyond counts.
// How it differs from the others: scans.js alerts on a saved scan over the whole market, levels.js on a price crossed during the day, gapPush.js on
// the gap trade at the open, push.js on exits, trims and earnings. None of them says that a stock of his has a tested entry waiting.
//
// "Already sent" lives in the row's own `meta` JSON (`sig: {date, sent}`), as levels.js does, so there is no migration; it is written only after a push
// went out. The nightly job can run twice an evening: the second run sends only what the first one didn't. Facts only.

import { sendPush, listSubscriptionsForUser, pruneSubscriptionById } from "./push.js";
import { HELD_STATES } from "./quotes.js";
import { validateMarket } from "./marketPush.js";
import { etDateStr } from "./time.js";
import { etMinutes, prevSession, NYSE_HOLIDAYS } from "./levels.js";

// Stocks spelled out in the push; the rest are counted.
export const SIGNAL_NAMES_MAX = 4;
// Bytes of text in one push at most: Web Push refuses payloads over about 4 KB, and phones show far less.
export const SIGNAL_BODY_MAX = 1500;
// Most new names accepted in one post (a normal evening has 5 to 30 in the whole market; the gap trade's zone opening adds up to 30).
export const SIGNAL_MAX_ITEMS = 1000;
// Minutes past midnight ET. From the open on, last evening's list is old news and nothing is sent.
export const SIGNAL_STALE_MIN = 9 * 60 + 30;

const TICKER = /^[A-Z0-9.\-]{1,10}$/;
const key = (t) => String(t).toUpperCase().replace(/\./g, "-"); // BRK.B here, BRK-B in the radar file
const parse = (s) => {
  try {
    return JSON.parse(s || "{}") || {};
  } catch {
    return {};
  }
};

/** PURE. The post's body → {ok, value} or {ok: false, error}. */
export function validateSignals(b) {
  const bad = (error) => ({ ok: false, error });
  if (!b || typeof b !== "object") return bad("body must be an object");
  if (typeof b.date !== "string" || !/^\d{4}-\d{2}-\d{2}$/.test(b.date) || Number.isNaN(Date.parse(b.date))) return bad("date must be YYYY-MM-DD");
  if (!Array.isArray(b.items) || b.items.length > SIGNAL_MAX_ITEMS) return bad("items must be an array");
  const text = (v, max) => typeof v === "string" && v.length > 0 && v.length <= max;
  for (const x of b.items) {
    if (!x || typeof x.t !== "string" || !TICKER.test(x.t) || !text(x.edge, 60) || !text(x.text, 160)) return bad("bad item");
    if (x.close != null && !(typeof x.close === "number" && x.close >= 0 && x.close <= 100)) return bad("bad item odds");
  }
  const q = b.qqq && typeof b.qqq.below === "number" ? { below: b.qqq.below, zone: b.qqq.zone === true } : null;
  const market = validateMarket(b.market);
  if (market === false) return bad("bad market");
  return { ok: true, value: { date: b.date, market, qqq: q, items: b.items.map(({ t, edge, text, close }) => ({ t, edge, text, close: close ?? null })) } };
}

/** PURE. Is this evening's list still ahead of the session it is for? */
export function isCurrent(date, now) {
  const today = etDateStr(now);
  if (date === today) return true;
  if (date !== prevSession(today)) return false;
  const { mins, weekend } = etMinutes(now);
  return weekend || NYSE_HOLIDAYS.has(today) || mins < SIGNAL_STALE_MIN;
}

/** PURE. One push for one user. hits: [{t, tag, edge, text, close}], his order. */
export function buildSignalPushPayload(hits, qqq, stamp) {
  const names = [...new Set(hits.map((h) => h.t))];
  const was = (h) => (h.close == null ? "" : h.close > 0 ? ` Close the evening before, ${h.close} in 100.` : " Close the evening before.");
  const cap = (s) => s.charAt(0).toUpperCase() + s.slice(1);
  const zone = qqq ? ` Nasdaq ${qqq.below.toFixed(1)}% below its high, ${qqq.zone ? "inside" : "outside"} the 4–15% zone.` : "";
  const more = names.length - SIGNAL_NAMES_MAX;
  const one = names.length === 1 && hits.length === 1 ? hits[0] : null;
  const fit = (s) => {
    const b = new TextEncoder().encode(s);
    return b.length <= SIGNAL_BODY_MAX ? s : `${new TextDecoder().decode(b.slice(0, SIGNAL_BODY_MAX)).replace(/\uFFFD+$/, "")}…`;
  };
  const line = (t) => {
    const mine = hits.filter((h) => h.t === t);
    return `${t} (${mine[0].tag}) ${mine.map((h) => `${h.edge}: ${h.text}`).join("; also ")}`;
  };
  return JSON.stringify({
    title: one ? `${one.t} turned on: ${one.edge}` : names.length === 1 ? `${names[0]} turned on ${hits.length} edges` : `${names.length} of your names turned on tonight`,
    body: fit(one ? `${cap(one.text)}. ${one.tag === "held" ? "You hold it." : `On your ${one.tag} list.`}${was(one)}` : `${names.slice(0, SIGNAL_NAMES_MAX).map(line).join(". ")}${more > 0 ? `. +${more} more` : ""}.`) + zone,
    tag: `finviz-signals-${stamp}`,
    url: "#today",
  });
}

/** One evening's list. Never throws on a push failure. */
export async function signalRun(db, { date, qqq, items }, { vapid, now = new Date(), sendPushFn = sendPush } = {}) {
  const out = { items: items.length, hits: 0, pushed: 0 };
  if (!isCurrent(date, now)) return { ...out, stale: true };
  if (!vapid || !items.length) return out;
  const byKey = new Map();
  for (const x of items) byKey.set(key(x.t), [...(byKey.get(key(x.t)) || []), x]);

  const marks = HELD_STATES.map(() => "?").join(", ");
  const held = (await db.prepare(`SELECT user_id, trade_id AS id, ticker, meta FROM positions WHERE state IN (${marks}) ORDER BY ticker`).bind(...HELD_STATES).all()).results ?? [];
  const watch = (await db.prepare(`SELECT user_id, id, ticker, meta FROM watchlist WHERE status = 'active' ORDER BY id DESC`).all()).results ?? [];
  const tierOf = (m) => (m.tier === "focus" ? "Focus" : m.tier === "ready" ? "Ready" : m.tier === "later" ? "Later" : "watch");
  const rows = [...held.map((r) => ({ ...r, table: "positions", tag: "held" })), ...watch.map((r) => ({ ...r, table: "watchlist", tag: tierOf(parse(r.meta)) }))]
    .filter((r) => byKey.has(key(r.ticker)))
    .map((r) => ({ ...r, sig: parse(r.meta).sig }));
  const order = ["held", "Focus", "Ready", "Later", "watch"];
  rows.sort((a, b) => order.indexOf(a.tag) - order.indexOf(b.tag));

  for (const user of new Set(rows.map((r) => r.user_id))) {
    const mine = rows.filter((r) => r.user_id === user);
    const sentOf = (k) => new Set(mine.filter((r) => key(r.ticker) === k && r.sig && r.sig.date === date).flatMap((r) => r.sig.sent || []));
    const hits = [], seen = new Set();
    for (const r of mine) {
      const k = key(r.ticker);
      if (seen.has(k)) continue; // held and watched: once, as held
      seen.add(k);
      const sent = sentOf(k);
      for (const x of byKey.get(k)) if (!sent.has(x.edge)) hits.push({ ...x, t: r.ticker, tag: r.tag });
    }
    if (!hits.length) continue;
    out.hits += hits.length;
    const payload = buildSignalPushPayload(hits, qqq, `${date}-${etMinutes(now).mins}`);
    let any = false;
    for (const sub of await listSubscriptionsForUser(db, user)) {
      try {
        const res = await sendPushFn(sub, vapid, payload);
        if (res && res.gone) await pruneSubscriptionById(db, sub.id);
        else if (res && res.ok) any = true;
      } catch {
        // best effort: next device
      }
    }
    if (!any) continue;
    out.pushed++;
    for (const r of mine) {
      const k = key(r.ticker), fresh = hits.filter((h) => key(h.t) === k).map((h) => h.edge);
      if (!fresh.length) continue;
      await db
        .prepare(`UPDATE ${r.table} SET meta = json_set(CASE WHEN json_valid(meta) THEN meta ELSE '{}' END, '$.sig', json(?)) WHERE user_id = ? AND ${r.table === "positions" ? "trade_id" : "id"} = ?`)
        .bind(JSON.stringify({ date, sent: [...sentOf(k), ...fresh] }), user, r.id)
        .run();
    }
  }
  return out;
}
