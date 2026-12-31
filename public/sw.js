// Offline support. Pages come from the network first so a new deploy shows up
// at once; hashed build assets never change, so they come from the cache.
const SCOPE = self.registration.scope;
const CACHE = 'mood-pixels:' + SCOPE;
const ASSET = /[\w\-./~]*\/_next\/static\/[\w\-./~]+\.(?:js|css)/g;

/** Store a page only after every asset it needs, so the offline copy is never half-updated. */
async function savePage(response) {
  const html = await response.clone().text();
  const cache = await caches.open(CACHE);
  const assets = new Set([...html.matchAll(ASSET)].map(match => new URL(match[0], SCOPE).href));
  await Promise.all([...assets].map(async url => {
    if (!(await cache.match(url))) await cache.add(url);
  }));
  await cache.put(SCOPE, response);
  for (const { url } of await cache.keys()) {
    if (url.includes('/_next/static/') && !assets.has(url)) await cache.delete(url);
  }
}

self.addEventListener('install', event => event.waitUntil((async () => {
  const response = await fetch(SCOPE, { cache: 'no-store' });
  if (!response.ok) throw Error('Page unavailable');
  await savePage(response);
  await self.skipWaiting();
})()));

self.addEventListener('activate', event => event.waitUntil(self.clients.claim()));

async function openPage(event) {
  try {
    const response = await fetch(event.request);
    if (response.ok) event.waitUntil(savePage(response.clone()).catch(() => {}));
    return response;
  } catch (error) {
    const saved = await caches.match(SCOPE, { cacheName: CACHE });
    if (saved) return saved;
    throw error;
  }
}

self.addEventListener('fetch', event => {
  const { request } = event;
  if (request.method !== 'GET' || !request.url.startsWith(SCOPE)) return;
  const url = new URL(request.url);
  if (request.mode === 'navigate') {
    if (url.pathname === new URL(SCOPE).pathname) event.respondWith(openPage(event));
  } else if (url.pathname.includes('/_next/static/')) {
    event.respondWith(caches.match(request, { cacheName: CACHE }).then(hit => hit || fetch(request)));
  }
});
