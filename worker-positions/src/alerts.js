// The app's Alerts page (ALERTS-PAGE, owner 2026-12-31: "ensure they are all able to be activated and used and surfaced well"):
// when each kind of push last went out, and a test push to the phone that asks. Read-only except for pruning a dead subscription.

import { sendPush, pruneSubscriptionById } from "./push.js";
import { isGapScan } from "./gapPush.js";

const parse = (s) => {
  try {
    return JSON.parse(s || "{}") || {};
  } catch {
    return {};
  }
};
const latest = (a) => a.filter(Boolean).sort().pop() ?? null;

/** {devices, last: {positions, levels, signals, scans, gap, market}}: trading dates (YYYY-MM-DD), null = never sent. */
export async function alertStatus(db, userId) {
  const all = async (sql, ...b) => (await db.prepare(sql).bind(...b).all()).results ?? [];
  const [subs, events, watch, pos, scans] = await Promise.all([
    all(`SELECT COUNT(*) AS n FROM push_subscriptions WHERE user_id = ?`, userId),
    all(
      `SELECT event_type AS k, MAX(trade_date) AS d FROM position_events WHERE user_id = ? AND event_type IN
       ('push_sent', 'preclose_push_sent', 'trim_push_sent', 'earnings_notified', 'market_push_sent', 'gap_push_sent') GROUP BY event_type`,
      userId
    ),
    all(`SELECT meta FROM watchlist WHERE user_id = ?`, userId),
    all(`SELECT meta FROM positions WHERE user_id = ?`, userId),
    all(`SELECT scr_json, last_push_date FROM saved_scans WHERE user_id = ? AND last_push_date IS NOT NULL`, userId),
  ]);
  const ev = Object.fromEntries(events.map((r) => [r.k, r.d]));
  const metas = watch.map((r) => parse(r.meta)), held = pos.map((r) => parse(r.meta));
  const pushed = (gap) => scans.filter((r) => isGapScan(parse(r.scr_json)) === gap).map((r) => r.last_push_date);
  return {
    devices: (subs[0] && subs[0].n) || 0,
    last: {
      positions: latest([ev.push_sent, ev.preclose_push_sent, ev.trim_push_sent, ev.earnings_notified]),
      levels: latest(metas.map((m) => m.alerts && m.alerts.date)),
      signals: latest([...metas, ...held].map((m) => m.sig && m.sig.date)),
      scans: latest(pushed(false)),
      gap: latest([ev.gap_push_sent, ...pushed(true)]),
      market: ev.market_push_sent ?? null,
    },
  };
}

/** A test push to one of the user's own devices. {ok} | {ok: false, reason: "unknown" | "off" | "gone" | "refused"}. */
export async function sendTest(db, userId, endpoint, { vapid, now = new Date(), sendPushFn = sendPush } = {}) {
  const sub = await db.prepare(`SELECT * FROM push_subscriptions WHERE user_id = ? AND endpoint = ?`).bind(userId, endpoint).first();
  if (!sub) return { ok: false, reason: "unknown" };
  if (!vapid) return { ok: false, reason: "off" };
  let res;
  try {
    res = await sendPushFn(sub, vapid, JSON.stringify({ title: "Alerts work on this phone", body: "This is the test you asked for.", tag: `finviz-test-${now.getTime()}`, url: "#today" }));
  } catch {
    return { ok: false, reason: "refused" };
  }
  if (res && res.gone) {
    await pruneSubscriptionById(db, sub.id);
    return { ok: false, reason: "gone" };
  }
  return res && res.ok ? { ok: true } : { ok: false, reason: "refused" };
}
