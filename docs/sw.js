// Bump CACHE on every release (see CLAUDE.md § Automation release-bump checklist):
// prepend a releases.json entry + update its `current` + bump CACHE here — all three
// together, so the new shell + releases.json aren't served from a stale cache.
const CACHE = 'finviz-v305';

self.addEventListener('install', e => {
  e.waitUntil(
    // cache: 'reload' skips the browser's own copy (Pages lets it keep one for 10 minutes): without it a
    // new version could store the OLD page and serve it until the next release.
    caches.open(CACHE).then(c => c.addAll([
      '/finviz-groups-tracker/',
      '/finviz-groups-tracker/manifest.json',
      '/finviz-groups-tracker/releases.json',
    ].map(u => new Request(u, { cache: 'reload' }))))
  );
  self.skipWaiting();
});

self.addEventListener('activate', e => {
  e.waitUntil(
    caches.keys()
      .then(keys => Promise.all(keys.filter(k => k !== CACHE).map(k => caches.delete(k))))
      .then(() => self.clients.claim())
      .then(() => self.clients.matchAll({ includeUncontrolled: true }))
      // TODO(SW-UPDATE-UX): if auto-reload proves disruptive (e.g. user mid-session),
      // switch to Option 2: post { type: 'SW_UPDATED' } here and show a "New version —
      // tap to refresh" toast in index.html instead of reloading automatically.
      .then(clients => clients.forEach(c => c.postMessage({ type: 'SW_RELOAD' })))
  );
});

// WS5-4b / PR-1 of issue #348 — the exit-signal push now carries an RFC 8291 aes128gcm-encrypted
// JSON payload ({title, body, ticker, tag, url}, see worker-positions/src/push.js
// buildExitPushPayload) so the notification can name the ticker and reason. event.data.json()
// decrypts automatically (the browser's push service does the RFC 8291 decryption before firing
// this event — this handler never touches raw ciphertext). A data-less push (event.data absent —
// an older/unexpected send, or any future decrypt-less fallback) still shows today's exact generic
// notification, so both paths stay backward-compatible.
self.addEventListener('push', event => {
  let data = null;
  try {
    data = event.data ? event.data.json() : null;
  } catch {
    data = null;
  }
  const title = data && data.title ? data.title : 'Exit signal';
  const body = data && data.body ? data.body : "A position hit an exit signal — open the app to confirm your fill or tap 'still holding'.";
  const tag = (data && data.tag) || 'finviz-exit';
  const url = (data && data.url) || '#positions';
  event.waitUntil(
    // renotify: a push that replaces an unread one with the same tag still rings.
    self.registration.showNotification(title, { body, tag, renotify: true, data: { url } })
  );
});

self.addEventListener('notificationclick', event => {
  event.notification.close();
  const root = '/finviz-groups-tracker/';
  // The push's own target hash (exit alerts: '#positions'; SCAN-ALERTS: '#themes/leaders').
  // Only a plain '#word/word' hash is used; anything else opens Positions as before.
  const want = event.notification.data && event.notification.data.url;
  const url = typeof want === 'string' && /^#[a-z]+(\/[a-z]+)?$/.test(want) ? want : '#positions';
  event.waitUntil(
    self.clients.matchAll({ type: 'window', includeUncontrolled: true }).then(clients => {
      for (const c of clients) {
        if (c.url.includes('/finviz-groups-tracker') && 'focus' in c) {
          c.focus();
          c.postMessage(url === '#positions' ? { type: 'OPEN_POSITIONS' } : { type: 'OPEN_URL', url });
          return undefined;
        }
      }
      return self.clients.openWindow(root + url);
    })
  );
});

self.addEventListener('fetch', e => {
  // Always fetch CSVs fresh from network — stale data defeats the purpose
  if (e.request.url.includes('raw.githubusercontent.com')) return;
  e.respondWith(
    caches.match(e.request).then(r => r || fetch(e.request))
  );
});
