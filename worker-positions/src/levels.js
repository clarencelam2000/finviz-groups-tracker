// Level alerts (LIVE-CROSS-PUSH, 2026-12-30): a push within minutes of a watched stock crossing its level, with the app closed.
//
// Every 5 minutes in market hours (wrangler.toml [triggers]) this reads the Focus list and every watch with a level of the owner's,
// prices them through the ticker-lookup worker's GET /ext (service binding LOOKUP; its 3-minute cache and Yahoo cooldown apply), and
// sends ONE combined push a run for what is new. Facts only: the stock, the price it crossed, the price now.
//
// "Already sent today" lives in the watch row's own `meta` JSON (`alerts: {date, sent}`), so there is no migration. It is written with
// json_set so a list or note edit made at the same moment isn't overwritten, and only after a push really went out, so a failed send is
// tried again on the next run. An edit that read the row just before can drop the note: worst case, one repeated push.

import { sendPush, listSubscriptionsForUser, pruneSubscriptionById } from "./push.js";
import { normalizeBar } from "./advance.js";
import { etDateStr } from "./time.js";

// The list whose stocks alert on the prior day's high and low. Others alert only on a level the owner set. "Focus" = might go today.
export const LEVEL_TIER = "focus";
// Minutes past midnight ET between which it runs: from the first finished 5-minute bar to the close.
export const LEVEL_FROM_MIN = 9 * 60 + 35;
export const LEVEL_TO_MIN = 16 * 60;
// Most stocks priced in one run, and per /ext call (= the lookup worker's EXT_MAX_SYMBOLS).
export const LEVEL_MAX_STOCKS = 72;
export const LEVEL_CHUNK = 12;
// The lookup worker's public address, as the app uses it: /ext keys its price cache and its Yahoo cooldown by origin, so a run in the same Cloudflare location shares both.
const LOOKUP_ORIGIN = "https://finviz-ticker-lookup.salmonbaby8.workers.dev";
// The stored bar's close may differ from the quote's previous close by this share at most. Catches an overnight split, whose levels would be wrong.
export const LEVEL_BASIS_TOL = 0.005;
// Crossings spelled out in the push body; the rest are counted.
export const LEVEL_NAMES_MAX = 5;

const parse = (s) => {
  try {
    return JSON.parse(s || "{}") || {};
  } catch {
    return {};
  }
};
const px = (v) => (v >= 1 ? v.toFixed(2) : v.toFixed(4));

/** PURE. Minutes past midnight and weekday in New York. */
export function etMinutes(now) {
  const p = Object.fromEntries(
    new Intl.DateTimeFormat("en-US", { timeZone: "America/New_York", weekday: "short", hour: "2-digit", minute: "2-digit", hourCycle: "h23" })
      .formatToParts(now)
      .map((x) => [x.type, x.value])
  );
  return { mins: Number(p.hour) * 60 + Number(p.minute), weekend: p.weekday === "Sat" || p.weekday === "Sun" };
}

// NYSE holidays, a copy of scripts/market_calendar.py (tests/test_level_holidays.py keeps them equal). Extend both together.
export const NYSE_HOLIDAYS = new Set([
  "2026-12-25", "2027-01-01", "2027-01-18", "2027-02-15", "2027-03-26", "2027-05-31", "2027-06-18", "2027-07-05",
  "2027-09-06", "2027-11-25", "2027-12-24", "2028-01-17", "2028-02-21", "2028-04-14", "2028-05-29", "2028-06-19",
  "2028-07-04", "2028-09-04", "2028-11-23", "2028-12-25", "2029-01-01", "2029-01-15", "2029-02-19", "2029-03-30",
  "2029-05-28", "2029-06-19", "2029-07-04", "2029-09-03", "2029-11-22", "2029-12-25",
]);

/** PURE. The trading day before `day` (YYYY-MM-DD). */
export function prevSession(day) {
  const d = new Date(`${day}T12:00:00Z`);
  do d.setUTCDate(d.getUTCDate() - 1);
  while (d.getUTCDay() % 6 === 0 || NYSE_HOLIDAYS.has(d.toISOString().slice(0, 10)));
  return d.toISOString().slice(0, 10);
}

/** PURE. What one watch has crossed today: [{key, tx, level, px}]. bar = its last settled bar, q = its /ext quote. A level counts only
 * when yesterday's close was on the other side, so a stock already over it doesn't alert every morning, and only while the price is past it
 * now, so a level set in the afternoon doesn't alert on the morning's high. The owner's level carries its type and price in its key: move it and it can alert again. */
export function crossings(watch, bar, q, today) {
  const r = q && q.reg;
  if (!bar || !r || q.date !== today || !(r.last > 0) || !(bar.close > 0) || !(q.prevClose > 0)) return [];
  if (bar.trade_date !== prevSession(today) || Math.abs(bar.close / q.prevClose - 1) > LEVEL_BASIS_TOL) return [];
  const out = [];
  const add = (key, tx, level) => out.push({ key, tx: `${tx} ${px(level)}`, level, px: r.last });
  const type = watch.level_type, own = type === "reclaim_20ma" ? bar.sma20 : type === "reclaim_50ma" ? bar.sma50 : watch.level_value;
  const mine = `level:${type}:${watch.level_value ?? ""}`;
  if (own > 0) {
    if (type === "above" && bar.close <= own && r.last > own) add(mine, "over your", own);
    else if (type === "below" && bar.close >= own && r.last < own) add(mine, "under your", own);
    else if (type && type.startsWith("reclaim") && bar.close < own && r.last > own) add(mine, `back over the ${type === "reclaim_20ma" ? 20 : 50}-day`, own);
  }
  if (parse(watch.meta).tier === LEVEL_TIER) {
    if (bar.high > 0 && r.last > bar.high) add("high", "over prior high", bar.high);
    if (bar.low > 0 && r.low < bar.low && r.last > bar.low) add("low", "undercut, back over prior low", bar.low);
  }
  return out;
}

/** PURE. One push for one user. items: [{ticker, tx, px}]. The tag carries the time, so a later push doesn't silently replace this one. */
export function buildLevelPushPayload(items, stamp) {
  const line = (x) => `${x.ticker} ${x.tx}`;
  const one = items.length === 1;
  const more = items.length - LEVEL_NAMES_MAX;
  return JSON.stringify({
    title: one ? line(items[0]) : `${new Set(items.map((x) => x.ticker)).size} watched stocks crossed a level`,
    body: one ? `Now ${px(items[0].px)}.` : items.slice(0, LEVEL_NAMES_MAX).map((x) => `${line(x)}, now ${px(x.px)}`).join("; ") + (more > 0 ? `; +${more} more` : ""),
    tag: `finviz-level-${stamp}`,
    url: "#morning/watchlist",
  });
}

async function watches(db) {
  const { results } = await db
    .prepare(
      `SELECT w.id, w.user_id, w.ticker, w.level_type, w.level_value, w.meta,
              q.trade_date AS b_date, q.close AS b_close, q.high AS b_high, q.low AS b_low, q.atr AS b_atr, q.raw AS b_raw
       FROM watchlist w
       JOIN (SELECT tq.* FROM ticker_quotes tq
             JOIN (SELECT ticker, MAX(trade_date) AS trade_date FROM ticker_quotes GROUP BY ticker) lb
               ON tq.ticker = lb.ticker AND tq.trade_date = lb.trade_date) q ON q.ticker = w.ticker
       WHERE w.status = 'active' ORDER BY w.id DESC`
    )
    .all();
  return (results ?? []).filter((w) => w.level_type || parse(w.meta).tier === LEVEL_TIER);
}

export async function quotes(lookup, tickers) {
  const out = {};
  for (let i = 0; i < tickers.length; i += LEVEL_CHUNK) {
    try {
      const res = await lookup.fetch(`${LOOKUP_ORIGIN}/ext?t=${tickers.slice(i, i + LEVEL_CHUNK).map(encodeURIComponent).join(",")}`);
      Object.assign(out, ((await res.json()) || {}).quotes || {});
    } catch {
      // best effort: the next run asks again
    }
  }
  return out;
}

/** One run. Never throws on a price or push failure. */
export async function levelRun(db, { lookup, vapid, now = new Date(), sendPushFn = sendPush }) {
  const out = { watched: 0, priced: 0, crossed: 0, pushed: 0 };
  const { mins, weekend } = etMinutes(now);
  if (weekend || mins < LEVEL_FROM_MIN || mins > LEVEL_TO_MIN || !vapid || !lookup) return { ...out, idle: true };
  const today = etDateStr(now);
  const rows = await watches(db);
  const subs = new Map(); // no push on any device: don't price that user's stocks
  for (const u of new Set(rows.map((w) => w.user_id))) subs.set(u, await listSubscriptionsForUser(db, u));
  const live = rows.filter((w) => subs.get(w.user_id).length);
  const tickers = [...new Set(live.map((w) => w.ticker))].slice(0, LEVEL_MAX_STOCKS);
  out.watched = tickers.length;
  if (new Set(live.map((w) => w.ticker)).size > tickers.length) out.left_out = new Set(live.map((w) => w.ticker)).size - tickers.length;
  if (!tickers.length) return out;
  const Q = await quotes(lookup, tickers);
  out.priced = tickers.filter((t) => Q[t] && !Q[t].error).length;

  const byUser = new Map();
  for (const w of live) {
    const a = parse(w.meta).alerts, sent = a && a.date === today && Array.isArray(a.sent) ? a.sent : [];
    const bar = normalizeBar({ trade_date: w.b_date, close: w.b_close, high: w.b_high, low: w.b_low, atr: w.b_atr, raw: w.b_raw });
    const fresh = crossings(w, bar, Q[w.ticker], today).filter((x) => !sent.includes(x.key));
    if (!fresh.length) continue;
    out.crossed += fresh.length;
    if (!byUser.has(w.user_id)) byUser.set(w.user_id, []);
    byUser.get(w.user_id).push({ id: w.id, sent: [...sent, ...fresh.map((x) => x.key)], items: fresh.map((x) => ({ ticker: w.ticker, ...x })) });
  }
  for (const [user, hits] of byUser) {
    const payload = buildLevelPushPayload(hits.flatMap((h) => h.items), `${today}-${mins}`);
    let any = false;
    for (const sub of subs.get(user)) {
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
    for (const h of hits) {
      await db
        .prepare(`UPDATE watchlist SET meta = json_set(COALESCE(meta, '{}'), '$.alerts', json(?)) WHERE user_id = ? AND id = ?`)
        .bind(JSON.stringify({ date: today, sent: h.sent }), user, h.id)
        .run();
    }
  }
  return out;
}
