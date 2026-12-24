"""Real Chromium offline/cache regression at a project-relative URL."""
from pathlib import Path
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread
from urllib.parse import urlsplit
import hashlib, re
from playwright.sync_api import sync_playwright
ROOT = Path(__file__).resolve().parents[1]
SW = (ROOT / 'sw.js').read_bytes()
assert ('shell-' + hashlib.sha256((ROOT / 'index.html').read_bytes()).hexdigest()[:24]).encode() in SW
state = {'version': 'OLD'}
class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args): pass
    def do_GET(self):
        path = urlsplit(self.path).path
        if path == '/impuls-site/sw.js':
            body, mime = SW, 'application/javascript'
        elif path in ['/impuls-site/', '/impuls-site/index.html']:
            body = ('<!doctype html><meta charset="utf-8"><p id="version">' + state['version'] + '</p>').encode()
            mime = 'text/html; charset=utf-8'
        elif path == '/impuls-site/brochures/example.pdf':
            body, mime = b'%PDF-1.4 OFFLINE-TEST', 'application/pdf'
        else:
            self.send_error(404); return
        self.send_response(200)
        self.send_header('Content-Type', mime)
        self.send_header('Cache-Control', 'no-store')
        self.end_headers(); self.wfile.write(body)
server = ThreadingHTTPServer(('127.0.0.1', 0), Handler)
Thread(target=server.serve_forever, daemon=True).start()
base = f'http://127.0.0.1:{server.server_port}/impuls-site/'
try:
    with sync_playwright() as pw:
        browser = pw.chromium.launch(headless=True, args=['--no-sandbox'])
        ctx = browser.new_context(service_workers='allow')
        page = ctx.new_page(); page.goto(base)
        page.evaluate("""async () => {
          const prefix = 'impuls-site:' + location.pathname + ':';
          await (await caches.open(prefix + 'obsolete')).put('old', new Response('OLD'));
          await (await caches.open('neighbour-app')).put('keep', new Response('KEEP'));
          await navigator.serviceWorker.register('./sw.js');
          await navigator.serviceWorker.ready;
        }""")
        page.wait_for_function('!!navigator.serviceWorker.controller')
        keys = page.evaluate('caches.keys()')
        assert 'neighbour-app' in keys and not any(k.endswith(':obsolete') for k in keys), keys
        print('PASS: activation removes own old generation, preserves neighbour cache')
        state['version'] = 'NEW'
        page.goto(base); assert page.locator('#version').inner_text() == 'NEW'
        page.wait_for_function("""async () => {
          const keys = await caches.keys();
          const key = keys.find(k => k.startsWith('impuls-site:'));
          const response = await (await caches.open(key)).match(new URL('index.html', location.href).href);
          return response && (await response.text()).includes('NEW');
        }""")
        for query in ['?release_check=1', '?release_check=2']:
            page.goto(base + query)
        page.evaluate("""async () => {
          const cache = await caches.open('neighbour-app');
          await cache.put(new URL('brochures/missing.pdf', location.href), new Response('FOREIGN'));
        }""")
        result = page.evaluate("""async () => {
          const r = await fetch('brochures/example.pdf'); return await r.text();
        }""")
        assert result == '%PDF-1.4 OFFLINE-TEST'
        page.wait_for_function("""async () => {
          const k = (await caches.keys()).find(k => k.startsWith('impuls-site:'));
          return !!(await (await caches.open(k)).match(new URL('brochures/example.pdf', location.href)));
        }""")
        entries = page.evaluate("""async () => {
          const k = (await caches.keys()).find(k => k.startsWith('impuls-site:'));
          return (await (await caches.open(k)).keys()).map(r => r.url);
        }""")
        assert not any('?' in u for u in entries), entries
        assert sum(u.endswith('/index.html') for u in entries) == 1, entries
        print('PASS: root refreshes canonical shell; query variants do not duplicate cache')
        ctx.set_offline(True)
        page.goto(base + 'index.html'); assert page.locator('#version').inner_text() == 'NEW'
        page.goto(base); assert page.locator('#version').inner_text() == 'NEW'
        page.goto(base + 'not-a-real-route'); assert page.locator('#version').inner_text() == 'NEW'
        print('PASS: offline root, index and navigation fallback return latest shell')
        result = page.evaluate("""async () => {
          const pdf = await (await fetch('brochures/example.pdf')).text();
          let foreignBlocked = false;
          try { await fetch('brochures/missing.pdf'); } catch (e) { foreignBlocked = true; }
          return {pdf, foreignBlocked};
        }""")
        assert result == {'pdf': '%PDF-1.4 OFFLINE-TEST', 'foreignBlocked': True}, result
        print('PASS: visited brochure available offline; foreign-cache response never reused')
        ctx.close(); browser.close()
finally:
    server.shutdown(); server.server_close()
