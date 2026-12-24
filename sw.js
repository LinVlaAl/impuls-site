/* Project-relative offline shell; only this application's cache is managed. */
const PREFIX = 'impuls-site:' + new URL(self.registration.scope).pathname + ':';
// Updated deterministically by build.py when the published HTML changes.
const CACHE = PREFIX + 'shell-50e2952195dbf93871d721d2';
const ROOT = self.registration.scope;
const SHELL = new URL('index.html', ROOT).href;
self.addEventListener('install', event => {
  event.waitUntil(caches.open(CACHE).then(cache => cache.addAll([SHELL])));
});
self.addEventListener('activate', event => {
  event.waitUntil(caches.keys().then(keys => Promise.all(keys.filter(key => key.startsWith(PREFIX) && key !== CACHE).map(key => caches.delete(key)))).then(() => self.clients.claim()));
});
self.addEventListener('fetch', event => {
  const request = event.request, url = new URL(request.url), base = new URL(ROOT);
  if (request.method !== 'GET' || url.origin !== base.origin || !url.pathname.startsWith(base.pathname)) return;
  if (request.headers.has('range')) return;
  const relative = url.pathname.slice(base.pathname.length);
  const isShell = relative === '' || relative === 'index.html';
  const isNavigation = request.mode === 'navigate';
  if (!isNavigation && !relative.startsWith('brochures/') && relative !== 'index.html') return;
  // Root, index.html and their query strings share one up-to-date shell.
  const key = isShell ? SHELL : request;
  event.respondWith(fetch(request).then(response => {
    if (response.ok && response.status === 200 && (!isNavigation || isShell)) {
      const copy = response.clone();
      event.waitUntil(caches.open(CACHE).then(cache => cache.put(key, copy)).catch(() => {}));
    }
    return response;
  }).catch(async () => {
    // Never read a response belonging to another application/cache generation.
    const cache = await caches.open(CACHE);
    const cached = await cache.match(key);
    if (cached) return cached;
    if (isNavigation) {
      const shell = await cache.match(SHELL);
      if (shell) return shell;
    }
    return Response.error();
  }));
});
