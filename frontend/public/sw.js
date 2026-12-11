/* The service worker: keeps the files that never change on this device.
 *
 * GitHub Pages tells browsers to keep every file for only ten minutes, and
 * cannot be told otherwise. This keeps, indefinitely:
 *
 *   js/app.<hash>.js   the bundle (scripts/build_assets.py): a new deploy is a
 *                      new name, so a kept copy can never be out of date;
 *   fonts/*, img/*     change perhaps once a year; bump VERSION when they do.
 *
 * EVERYTHING ELSE GOES TO THE NETWORK AS USUAL: index.html, config.js,
 * announcement.json, and every API call. Nothing here can serve a stale page
 * or stale data.
 */

const VERSION = "v1";
const CACHE = `cajcl-static-${VERSION}`;
const KEEP = /\/(js\/app\.[0-9a-f]{10}\.js|fonts\/[\w.-]+\.woff2|img\/[\w.-]+\.(png|ico|svg|webp))$/;

self.addEventListener("install", () => self.skipWaiting());

self.addEventListener("activate", (event) => {
  event.waitUntil((async () => {
    for (const name of await caches.keys()) {
      if (name !== CACHE) await caches.delete(name);
    }
    await self.clients.claim();
  })());
});

self.addEventListener("fetch", (event) => {
  const request = event.request;
  if (request.method !== "GET") return;
  const url = new URL(request.url);
  if (url.origin !== self.location.origin || !KEEP.test(url.pathname)) return;

  event.respondWith((async () => {
    const cache = await caches.open(CACHE);
    const kept = await cache.match(request);
    if (kept) return kept;
    const response = await fetch(request);
    if (response.ok) {
      // A new bundle replaces the old ones rather than piling up beside them.
      if (/\/js\/app\./.test(url.pathname)) {
        for (const old of await cache.keys()) {
          if (/\/js\/app\./.test(old.url)) await cache.delete(old);
        }
      }
      await cache.put(request, response.clone());
    }
    return response;
  })());
});
