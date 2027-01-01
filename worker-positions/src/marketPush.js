// "The market switched" (MARKET-PUSH, 2026-12-31): one push the evening of the Nasdaq's second close in a row in or out of the 4-15% zone, or its close back over a
// falling 50-day. Those are the market reads that sorted the tested edges' results (knowledge/turn-edges-2026-12.md, gap-trend-width-2026-12.md).
//
// scripts/signals_night.py works out the switch and its words from the app's own numbers and posts them with the evening's list. This only
// sends them, once an evening per user: the marker is a position_events row under trade_id MARKET_ID, written after a push went out.

import { sendPush, listSubscriptionsForUser, pruneSubscriptionById } from "./push.js";
import { isoUtc } from "./time.js";
import { isCurrent } from "./signalPush.js";

// Not a trade: the trade_id that market-wide and gap-trade push markers are stored under, so the Alerts page can say when each last fired.
export const MARKET_ID = "market";
export const MARKET_TITLE_MAX = 90;
export const MARKET_BODY_MAX = 400;

/** PURE. The post's `market` → {title, body}, or null when there is nothing to say. Throws nothing; `false` = malformed. */
export function validateMarket(m) {
  if (m == null) return null;
  const text = (v, max) => typeof v === "string" && v.length > 0 && v.length <= max;
  return typeof m === "object" && text(m.title, MARKET_TITLE_MAX) && text(m.body, MARKET_BODY_MAX) ? { title: m.title, body: m.body } : false;
}

export async function logSent(db, userId, date, type, now) {
  await db
    .prepare(`INSERT INTO position_events (trade_id, user_id, ts, trade_date, event_type, payload) VALUES (?, ?, ?, ?, ?, '{}')`)
    .bind(MARKET_ID, userId, isoUtc(now), date, type)
    .run();
}

/** One evening's switch, to every user with a device. Never throws on a push failure. */
export async function marketRun(db, { date, market }, { vapid, now = new Date(), sendPushFn = sendPush } = {}) {
  const out = { pushed: 0 };
  if (!market || !vapid || !isCurrent(date, now)) return out;
  const { results } = await db.prepare(`SELECT DISTINCT user_id FROM push_subscriptions`).all();
  for (const { user_id } of results ?? []) {
    const told = await db
      .prepare(`SELECT 1 FROM position_events WHERE trade_id = ? AND user_id = ? AND trade_date = ? AND event_type = 'market_push_sent' LIMIT 1`)
      .bind(MARKET_ID, user_id, date)
      .first();
    if (told) continue;
    let any = false;
    for (const sub of await listSubscriptionsForUser(db, user_id)) {
      try {
        const res = await sendPushFn(sub, vapid, JSON.stringify({ ...market, tag: `finviz-market-${date}`, url: "#today" }));
        if (res && res.gone) await pruneSubscriptionById(db, sub.id);
        else if (res && res.ok) any = true;
      } catch {
        // best effort: next device
      }
    }
    if (!any) continue;
    out.pushed++;
    await logSent(db, user_id, date, "market_push_sent", now);
  }
  return out;
}
