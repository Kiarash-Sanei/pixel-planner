// Replaces the old site's offline worker with one that cleans up and removes itself.
self.addEventListener('install', () => self.skipWaiting());
self.addEventListener('activate', event => event.waitUntil((async () => {
  // Other projects share this origin, so only touch our own cache.
  await caches.delete('mood-pixels:' + self.registration.scope);
  await self.registration.unregister();
})()));
