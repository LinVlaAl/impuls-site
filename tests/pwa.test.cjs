'use strict';
const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');
const root = path.join(__dirname, '..');
const source = fs.readFileSync(path.join(root, 'sw.js'), 'utf8');
const manifest = JSON.parse(fs.readFileSync(path.join(root, 'manifest.json'), 'utf8'));

function harness(scope = 'https://example.test/impuls-site/') {
  const handlers = {};
  const stores = new Map();
  const network = [];
  const state = { offline: false, status: 200, failPut: false, claimed: false, skipped: false };
  const keyOf = request => typeof request === 'string' ? request : request.url;
  async function fetchMock(request) {
    const url = keyOf(request);
    network.push(url);
    if (state.offline) throw new Error('offline');
    return new Response('network:' + url, { status: state.status });
  }
  const cachesMock = {
    async open(name) {
      if (!stores.has(name)) stores.set(name, new Map());
      const entries = stores.get(name);
      return {
        async addAll(urls) {
          for (const url of urls) {
            const response = await fetchMock(url);
            if (!response.ok) throw new Error('precache failed');
            entries.set(url, response.clone());
          }
        },
        async match(request) {
          const response = entries.get(keyOf(request));
          return response && response.clone();
        },
        async put(request, response) {
          if (state.failPut) throw new Error('quota');
          entries.set(keyOf(request), response.clone());
        }
      };
    },
    async keys() { return Array.from(stores.keys()); },
    async delete(name) { return stores.delete(name); }
  };
  const self = {
    registration: { scope },
    addEventListener(name, handler) { handlers[name] = handler; },
    async skipWaiting() { state.skipped = true; },
    clients: { async claim() { state.claimed = true; } }
  };
  vm.runInNewContext(source, { self, caches: cachesMock, URL, Response, fetch: fetchMock });
  return {
    state, stores, network,
    async lifecycle(name) {
      let pending;
      handlers[name]({ waitUntil(promise) { pending = promise; } });
      await pending;
    },
    async request(relative, overrides = {}) {
      const request = Object.assign({
        url: new URL(relative, scope).href,
        method: 'GET', mode: 'cors', headers: new Headers()
      }, overrides);
      let pending;
      handlers.fetch({ request, respondWith(promise) { pending = promise; } });
      return pending;
    }
  };
}

for (const scope of ['https://example.test/impuls-site/', 'https://example.test/']) {
  test('precache and offline navigation under ' + scope, async () => {
    const app = harness(scope);
    await app.lifecycle('install');
    assert.equal(app.state.skipped, true);
    for (const asset of ['', 'index.html', 'manifest.json', 'icon-192.png', 'icon-512.png']) {
      assert.ok(app.network.includes(new URL(asset, scope).href));
    }
    app.state.offline = true;
    for (const relative of ['', 'index.html', '?utm_source=test']) {
      const response = await app.request(relative, { mode: 'navigate' });
      assert.equal(response.status, 200);
      assert.equal(await response.text(), 'network:' + new URL('index.html', scope).href);
    }
  });
}

test('previously fetched project PDF is available offline', async () => {
  const app = harness();
  const online = await app.request('brochures/model.pdf');
  const expected = await online.text();
  app.state.offline = true;
  assert.equal(await (await app.request('brochures/model.pdf')).text(), expected);
});

test('unvisited PDF has a network error offline, not an HTML document', async () => {
  const app = harness();
  await app.lifecycle('install');
  app.state.offline = true;
  assert.equal((await app.request('brochures/missing.pdf')).type, 'error');
});

test('successful navigation refreshes the offline shell', async () => {
  const app = harness();
  await app.lifecycle('install');
  await app.request('', { mode: 'navigate' });
  app.state.offline = true;
  assert.equal(await (await app.request('index.html', { mode: 'navigate' })).text(),
    'network:https://example.test/impuls-site/');
});

test('non-200 network response is returned without overwriting the shell', async () => {
  const app = harness();
  await app.lifecycle('install');
  app.state.status = 503;
  assert.equal((await app.request('', { mode: 'navigate' })).status, 503);
  app.state.offline = true;
  assert.equal(await (await app.request('', { mode: 'navigate' })).text(),
    'network:https://example.test/impuls-site/index.html');
});

test('cache write failure preserves a successful network response', async () => {
  const app = harness();
  app.state.failPut = true;
  const response = await app.request('brochures/model.pdf');
  assert.equal(response.status, 200);
  assert.match(await response.text(), /^network:/);
});

test('API, other sites, other applications, range and write requests pass through', async () => {
  const app = harness();
  assert.equal(await app.request('api/all'), undefined);
  assert.equal(await app.request('/api/all'), undefined);
  assert.equal(await app.request('/other/index.html', { mode: 'navigate' }), undefined);
  assert.equal(await app.request('https://other.test/impuls-site/brochures/a.pdf'), undefined);
  assert.equal(await app.request('brochures/a.pdf', { headers: new Headers({ Range: 'bytes=0-9' }) }), undefined);
  assert.equal(await app.request('brochures/a.pdf', { method: 'POST' }), undefined);
  assert.equal(await app.request('brochures/a.pdf?custom=1'), undefined);
  assert.equal(app.network.length, 0);
});

test('activation removes only own obsolete caches and the known legacy cache', async () => {
  const app = harness();
  const prefix = 'impul:https://example.test/impuls-site/:';
  for (const name of [prefix + 'v1', prefix + 'v2', 'impul-v1', 'another-app', 'impul:https://example.test/other/:v1']) {
    app.stores.set(name, new Map());
  }
  await app.lifecycle('activate');
  assert.equal(app.stores.has(prefix + 'v1'), false);
  assert.equal(app.stores.has('impul-v1'), false);
  assert.equal(app.stores.has(prefix + 'v2'), true);
  assert.equal(app.stores.has('another-app'), true);
  assert.equal(app.stores.has('impul:https://example.test/other/:v1'), true);
  assert.equal(app.state.claimed, true);
});

test('manifest identity, scope and icons resolve within the project', () => {
  const manifestURL = 'https://example.test/impuls-site/manifest.json';
  for (const field of ['id', 'start_url', 'scope']) {
    assert.equal(new URL(manifest[field], manifestURL).href, 'https://example.test/impuls-site/');
  }
  for (const icon of manifest.icons) {
    assert.ok(new URL(icon.src, manifestURL).pathname.startsWith('/impuls-site/'));
    assert.ok(fs.existsSync(path.join(root, icon.src)));
  }
});
