// Saved Leaders scans + nightly scan alerts (SCAN-ALERTS, owner yes 2026-12-17).
// Design: planning/scan-alerts.md. Table: migrations/0009_saved_scans.sql.
//
// Two callers:
//  - The PWA (owner bearer): GET /scans, PUT /scans/:id, DELETE /scans/:id. Per-id writes merged by
//    `updated_at`, so two devices can't wipe each other; a delete is a tombstone.
//  - The nightly evaluator (service token, scripts/scan_alerts.js in theme_breadth.yml): GET
//    /scans/defs for the alerting scans, then POST /scans/results with each scan's matches on the
//    fresh radar file. This module diffs them against the last stored set and sends ONE combined
//    push per user for the scans with new names. Facts only: scan name, counts, tickers.

import { sendPush, listSubscriptionsForUser, pruneSubscriptionById } from "./push.js";
import { isoUtc } from "./time.js";

// Most live (not deleted) saved scans per user. Matches the PWA's SCREEN_SCANS_MAX (docs/index.html).
export const SCANS_MAX_PER_USER = 12;
// Most tickers accepted per scan in one results post (the radar universe is ~2,300 names).
export const SCAN_MAX_SYMS = 3000;
// A ticker as the radar file keys it (Yahoo form, e.g. BRK-B). Anything else is refused.
export const SCAN_TICKER_RE = /^[A-Z0-9.\-]{1,10}$/;
// Skip the whole night (store nothing, push nothing) when the radar run priced less than this share
// of its universe: a thin file would show names coming back as "new" the next night. Our number,
// not the owner's (planning/scan-alerts.md § 5).
export const SCAN_ALERT_MIN_COVERAGE = 0.98;
// New names listed per scan in the push body; the rest are counted.
export const SCAN_PUSH_NAMES_MAX = 5;
// A scan id from the PWA (`s<epoch ms>` today). Bounded so a path can't carry anything else.
export const SCAN_ID_RE = /^[A-Za-z0-9_\-]{1,40}$/;
// Caps mirrored by the table's CHECK constraints.
export const SCAN_NAME_MAX = 32;
export const SCAN_JSON_MAX = 4096;

const ISO_DATE_RE = /^\d{4}-\d{2}-\d{2}$/;

// ── Owner: validate a PUT body ───────────────────────────────────────────────────────────────
export function validateScanPut(id, body) {
  if (!SCAN_ID_RE.test(String(id || ""))) return { ok: false, error: "invalid scan id" };
  if (!body || typeof body !== "object") return { ok: false, error: "body must be an object" };
  const name = typeof body.name === "string" ? body.name.trim() : "";
  if (!name || name.length > SCAN_NAME_MAX) return { ok: false, error: `name must be 1-${SCAN_NAME_MAX} characters` };
  if (!body.scr || typeof body.scr !== "object" || Array.isArray(body.scr)) return { ok: false, error: "scr must be an object" };
  const scr_json = JSON.stringify(body.scr);
  if (scr_json.length > SCAN_JSON_MAX) return { ok: false, error: "scr too large" };
  if (typeof body.scr_key !== "string" || !body.scr_key || body.scr_key.length > SCAN_JSON_MAX) {
    return { ok: false, error: "scr_key must be a non-empty string" };
  }
  if (typeof body.alert !== "boolean") return { ok: false, error: "alert must be true or false" };
  const updated_at = typeof body.updated_at === "string" ? body.updated_at : "";
  if (!updated_at || Number.isNaN(Date.parse(updated_at))) return { ok: false, error: "updated_at must be an ISO time" };
  // ALERTS-PAGE: what the scan matches in the app right now, so the first evening after the bell goes on already has something to compare with.
  let seen = null;
  if (body.seen != null) {
    const syms = tickerList(body.seen.syms);
    if (!syms || typeof body.seen.date !== "string" || !ISO_DATE_RE.test(body.seen.date)) return { ok: false, error: "bad seen" };
    seen = { date: body.seen.date, syms: [...new Set(syms)].sort() };
  }
  return { ok: true, value: { id: String(id), name, scr_json, scr_key: body.scr_key, alert: body.alert ? 1 : 0, updated_at, seen } };
}

function parseJson(text, fallback) {
  try {
    return text ? JSON.parse(text) : fallback;
  } catch {
    return fallback;
  }
}

// Row → the shape the PWA reads.
export function scanOut(row) {
  return {
    id: row.id,
    name: row.name,
    scr: parseJson(row.scr_json, {}),
    scr_key: row.scr_key,
    alert: row.alert === 1,
    last_date: row.last_date ?? null,
    last_syms: row.last_syms ? parseJson(row.last_syms, null) : null,
    updated_at: row.updated_at,
    deleted_at: row.deleted_at ?? null,
  };
}

export async function listScans(db, userId) {
  const { results } = await db.prepare(`SELECT * FROM saved_scans WHERE user_id = ? ORDER BY id`).bind(userId).all();
  return (results ?? []).map(scanOut);
}

async function readScan(db, userId, id) {
  return db.prepare(`SELECT * FROM saved_scans WHERE user_id = ? AND id = ?`).bind(userId, id).first();
}

// Upsert one scan. An older write than the stored one is ignored (returns {scan, stale:true}). The
// baseline (last_date / last_syms) resets when the screen changes, when a deleted scan comes back,
// or when the bell goes from off to on, so the first night after any of those never diffs against an
// old match set. The app sends what the scan matches now (`seen`) as the new baseline; without it the first night is one.
export async function putScan(db, userId, v) {
  const cur = await readScan(db, userId, v.id);
  if (cur && v.updated_at < cur.updated_at) return { scan: scanOut(cur), stale: true };
  if (!cur || cur.deleted_at) {
    const live = await db
      .prepare(`SELECT COUNT(*) AS n FROM saved_scans WHERE user_id = ? AND deleted_at IS NULL`)
      .bind(userId)
      .first();
    if ((live && live.n) >= SCANS_MAX_PER_USER) return { error: `at most ${SCANS_MAX_PER_USER} saved scans`, status: 400 };
  }
  const seen = v.alert === 1 && v.seen ? v.seen : null, baseDate = seen ? seen.date : null, baseSyms = seen ? JSON.stringify(seen.syms) : null;
  if (!cur) {
    await db
      .prepare(
        `INSERT INTO saved_scans (user_id, id, name, scr_json, scr_key, alert, updated_at, last_date, last_syms) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)`
      )
      .bind(userId, v.id, v.name, v.scr_json, v.scr_key, v.alert, v.updated_at, baseDate, baseSyms)
      .run();
  } else {
    const reset = cur.scr_key !== v.scr_key || !!cur.deleted_at || (cur.alert === 0 && v.alert === 1);
    await db
      .prepare(
        `UPDATE saved_scans SET name = ?, scr_json = ?, scr_key = ?, alert = ?, updated_at = ?, deleted_at = NULL,
           last_date = CASE WHEN ? THEN ? ELSE last_date END,
           last_syms = CASE WHEN ? THEN ? ELSE last_syms END,
           last_push_date = CASE WHEN ? THEN NULL ELSE last_push_date END
         WHERE user_id = ? AND id = ?`
      )
      .bind(v.name, v.scr_json, v.scr_key, v.alert, v.updated_at, reset ? 1 : 0, baseDate, reset ? 1 : 0, baseSyms, reset ? 1 : 0, userId, v.id)
      .run();
  }
  return { scan: scanOut(await readScan(db, userId, v.id)) };
}

// Tombstone: kept so another device's older copy can't bring it back.
export async function deleteScan(db, userId, id, now = isoUtc()) {
  const r = await db
    .prepare(`UPDATE saved_scans SET deleted_at = ?, alert = 0, updated_at = ? WHERE user_id = ? AND id = ?`)
    .bind(now, now, userId, id)
    .run();
  return { changed: ((r && r.meta && r.meta.changes) || 0) > 0 };
}

// ── Service: alerting scans for the evaluator ─────────────────────────────────────────────────
export async function scanDefs(db) {
  const { results } = await db
    .prepare(`SELECT user_id, id, scr_json, scr_key, last_syms FROM saved_scans WHERE alert = 1 AND deleted_at IS NULL ORDER BY user_id, id`)
    .all();
  return (results ?? []).map((r) => ({
    user_id: r.user_id,
    id: r.id,
    scr: parseJson(r.scr_json, {}),
    scr_key: r.scr_key,
    last_syms: r.last_syms ? parseJson(r.last_syms, null) : null,
  }));
}

function tickerList(v) {
  if (!Array.isArray(v) || v.length > SCAN_MAX_SYMS) return null;
  for (const t of v) if (typeof t !== "string" || !SCAN_TICKER_RE.test(t)) return null;
  return v;
}

export function validateScanResults(body) {
  if (!body || typeof body !== "object") return { ok: false, error: "body must be an object" };
  const { radar_date, coverage, results } = body;
  if (typeof radar_date !== "string" || !ISO_DATE_RE.test(radar_date) || Number.isNaN(Date.parse(radar_date))) {
    return { ok: false, error: "radar_date must be YYYY-MM-DD" };
  }
  if (typeof coverage !== "number" || !(coverage >= 0 && coverage <= 1)) return { ok: false, error: "coverage must be 0..1" };
  if (!Array.isArray(results) || results.length > 1000) return { ok: false, error: "results must be an array" };
  const out = [];
  for (const r of results) {
    if (!r || typeof r !== "object") return { ok: false, error: "bad result" };
    if (typeof r.user_id !== "string" || !r.user_id || typeof r.scr_key !== "string" || !SCAN_ID_RE.test(String(r.id || ""))) {
      return { ok: false, error: "bad result identity" };
    }
    const syms = tickerList(r.syms);
    const carry = tickerList(r.carry === undefined ? [] : r.carry);
    if (!syms || !carry) return { ok: false, error: "bad tickers" };
    out.push({ user_id: r.user_id, id: r.id, scr_key: r.scr_key, syms, carry });
  }
  return { ok: true, value: { radar_date, coverage, results: out } };
}

// Pure: the combined push for one user. items: [{name, fresh: [tickers], total}].
export function buildScanPushPayload(items, date = "") {
  const n = items.reduce((s, x) => s + x.fresh.length, 0);
  const parts = items.map((x) => {
    const shown = x.fresh.slice(0, SCAN_PUSH_NAMES_MAX).join(", ");
    const more = x.fresh.length > SCAN_PUSH_NAMES_MAX ? ` +${x.fresh.length - SCAN_PUSH_NAMES_MAX}` : "";
    return `${x.name}: ${x.fresh.length} new (${shown}${more}) · ${x.total} match`;
  });
  return JSON.stringify({
    title: `Scans: ${n} new name${n === 1 ? "" : "s"}`,
    body: parts.join("; "),
    tag: `finviz-scans-${date}`, // per evening: an unread push from the night before would otherwise be replaced without a sound
    url: "#themes/leaders",
  });
}

// Store each scan's matches for radar_date and push the new names. Never throws on a push failure.
export async function applyScanResults(db, { radar_date, coverage, results }, { vapid = null, sendPushFn = sendPush } = {}) {
  const out = { evaluated: 0, baselined: 0, skipped: 0, pushed: 0, users_pushed: 0 };
  if (coverage < SCAN_ALERT_MIN_COVERAGE) return { ...out, skipped_coverage: true };

  const byUser = new Map(); // user_id -> [{id, name, fresh, total}]
  for (const r of results) {
    const row = await readScan(db, r.user_id, r.id);
    if (!row || row.alert !== 1 || row.deleted_at || row.scr_key !== r.scr_key || (row.last_date && radar_date <= row.last_date)) {
      out.skipped++;
      continue;
    }
    const syms = [...new Set(r.syms)].sort();
    const stored = [...new Set([...syms, ...r.carry])].sort();
    const prev = row.last_date && row.last_syms ? parseJson(row.last_syms, null) : null;
    const res = await db
      .prepare(
        `UPDATE saved_scans SET last_date = ?, last_syms = ?
         WHERE user_id = ? AND id = ? AND scr_key = ? AND alert = 1 AND deleted_at IS NULL AND last_date IS ?`
      )
      .bind(radar_date, JSON.stringify(stored), r.user_id, r.id, r.scr_key, row.last_date ?? null)
      .run();
    if (((res && res.meta && res.meta.changes) || 0) !== 1) {
      out.skipped++; // another run got there first
      continue;
    }
    out.evaluated++;
    if (!Array.isArray(prev)) {
      out.baselined++;
      continue;
    }
    const had = new Set(prev);
    const fresh = syms.filter((s) => !had.has(s));
    if (!fresh.length) continue;
    if (!byUser.has(r.user_id)) byUser.set(r.user_id, []);
    byUser.get(r.user_id).push({ id: r.id, name: row.name, fresh, total: syms.length });
  }

  if (!vapid) return out;
  for (const [userId, items] of byUser) {
    try {
      const subs = await listSubscriptionsForUser(db, userId);
      if (!subs.length) continue;
      const payload = buildScanPushPayload(items, radar_date);
      let any = false;
      for (const sub of subs) {
        try {
          const res = await sendPushFn(sub, vapid, payload);
          if (res && res.gone) await pruneSubscriptionById(db, sub.id);
          else if (res && res.ok) {
            any = true;
            out.pushed++;
          }
        } catch {
          // best effort: next subscription
        }
      }
      // Known gap (documented in worker-positions/CLAUDE.md): the match sets were stored before
      // this send, so a night where no push reaches a device (no VAPID keys, no subscription,
      // every send failing) uses up that night's new names. last_push_date records the nights a
      // push did go out, for checking that from D1.
      if (any) {
        out.users_pushed++;
        for (const it of items) {
          await db.prepare(`UPDATE saved_scans SET last_push_date = ? WHERE user_id = ? AND id = ?`).bind(radar_date, userId, it.id).run();
        }
      }
    } catch {
      // best effort: next user
    }
  }
  return out;
}
