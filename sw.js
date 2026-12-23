'use strict';

// Resolve every path relative to the application, not the domain root.
var BASE = new URL('./', self.registration.scope);
var PREFIX = 'impul:' + BASE.href + ':';
var CACHE = PREFIX + 'v2';
var SHELL = new URL('index.html', BASE).href;
var CORE = ['', 'index.html', 'manifest.json', 'icon-192.png', 'icon-512.png'].map(function (name) {
  return new URL(name, BASE).href;
});

self.addEventListener('install', function (event) {
  event.waitUntil(caches.open(CACHE).then(function (cache) {
    return cache.addAll(CORE);
  }).then(function () { return self.skipWaiting(); }));
});

self.addEventListener('activate', function (event) {
  event.waitUntil(caches.keys().then(function (keys) {
    return Promise.all(keys.filter(function (key) {
      return (key.indexOf(PREFIX) === 0 && key !== CACHE) || key === 'impul-v1';
    }).map(function (key) { return caches.delete(key); }));
  }).then(function () { return self.clients.claim(); }));
});

self.addEventListener('fetch', function (event) {
  var request = event.request;
  if (request.method !== 'GET' || request.headers.has('range')) return;
  var url = new URL(request.url);
  if (url.origin !== BASE.origin || url.pathname.indexOf(BASE.pathname) !== 0) return;

  var relative = url.pathname.slice(BASE.pathname.length);
  var navigation = request.mode === 'navigate' && (relative === '' || relative === 'index.html');
  var asset = relative === 'manifest.json' || relative === 'icon-192.png' || relative === 'icon-512.png' ||
    (relative.indexOf('brochures/') === 0 && /\.pdf$/i.test(relative));
  if (!navigation && (!asset || url.search)) return;

  event.respondWith(caches.open(CACHE).then(async function (cache) {
    var response;
    try {
      response = await fetch(request);
    } catch (error) {
      var cached = await cache.match(request);
      if (!cached && navigation) cached = await cache.match(SHELL);
      return cached || Response.error();
    }
    if (response.status === 200) {
      try {
        await cache.put(navigation ? SHELL : request, response.clone());
      } catch (error) {
        // A cache write error must not discard a successful network response.
      }
    }
    return response;
  }));
});
