/* Project-relative offline shell; only this application's cache is managed. */
const PREFIX = 'impuls-site:' + new URL(self.registration.scope).pathname + ':';
const CACHE = PREFIX + '20261224-r1';
const ROOT = self.registration.scope;
self.addEventListener('install', event => {
  event.waitUntil(caches.open(CACHE).then(cache => cache.addAll([ROOT, new URL('index.html', ROOT).href])));
});
self.addEventListener('activate', event => {
  event.waitUntil(caches.keys().then(keys => Promise.all(keys.filter(key => key.startsWith(PREFIX) && key !== CACHE).map(key => caches.delete(key)))).then(() => self.clients.claim()));
});
self.addEventListener('fetch', event => {
  const request = event.request, url = new URL(request.url), base = new URL(ROOT);
  if (request.method !== 'GET' || url.origin !== base.origin || !url.pathname.startsWith(base.pathname)) return;
  if (request.headers.has('range')) return;
  const relative = url.pathname.slice(base.pathname.length);
  if (request.mode !== 'navigate' && !relative.startsWith('brochures/') && relative !== 'index.html') return;
  event.respondWith(fetch(request).then(response => {
    if (response.ok && response.status === 200) {
      const copy = response.clone();
      event.waitUntil(caches.open(CACHE).then(cache => cache.put(request, copy)).catch(() => {}));
    }
    return response;
  }).catch(async () => {
    const cached = await caches.match(request);
    if (cached) return cached;
    if (request.mode === 'navigate') {
      const shell = await caches.match(new URL('index.html', ROOT).href);
      if (shell) return shell;
    }
    return Response.error();
  }));
});
