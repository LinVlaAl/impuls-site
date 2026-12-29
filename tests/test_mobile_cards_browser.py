"""Mobile product-card layout regression: no page overflow at phone widths.
Run build.py first. Uses the locally built index; makes no network requests.
"""
from pathlib import Path
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread
import os
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
HTML = (ROOT / 'index.html').read_text(encoding='utf-8')

class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass
    def do_GET(self):
        self.send_response(200)
        self.send_header('Content-Type', 'text/html; charset=utf-8')
        self.end_headers()
        self.wfile.write(HTML.encode('utf-8'))

server = ThreadingHTTPServer(('127.0.0.1', 0), Handler)
Thread(target=server.serve_forever, daemon=True).start()
try:
    with sync_playwright() as pw:
        name = os.environ.get('BROWSER', 'chromium')
        browser = getattr(pw, name).launch(headless=True, **({'args': ['--no-sandbox']} if name == 'chromium' else {}))
        page = browser.new_page()
        errors = []
        page.on('pageerror', lambda error: errors.append(str(error)))
        for width in (320, 360, 390, 720, 1440):
            page.set_viewport_size({'width': width, 'height': 900})
            page.goto(f'http://127.0.0.1:{server.server_port}/', wait_until='load')
            page.locator('#page-products').evaluate('(el) => { el.hidden = false; }')
            result = page.evaluate("""() => {
              const page = document.querySelector('#page-products');
              const cards = Array.from(page.querySelectorAll('.cards'));
              const boxes = cards.flatMap(group => [group, ...group.querySelectorAll('.card')]);
              return {
                viewport: innerWidth,
                document: document.documentElement.scrollWidth,
                groups: cards.length,
                columns: cards[0] ? getComputedStyle(cards[0]).gridTemplateColumns.split(' ').length : 0,
                overflow: boxes.filter(el => {
                  const r = el.getBoundingClientRect();
                  return r.left < -1 || r.right > innerWidth + 1 || el.scrollWidth > el.clientWidth + 1;
                }).length
              };
            }""")
            assert result['groups'] > 0, 'product cards not found'
            assert result['document'] <= width, f'document horizontal overflow at {width}px: {result}'
            assert result['overflow'] == 0, f'card/grid overflow at {width}px: {result}'
            if width <= 720:
                assert result['columns'] == 1, f'cards must stack on mobile: {result}'
        assert not errors, errors
        print('PASS mobile product cards: 320, 360, 390, 720, 1440px; no horizontal overflow')
        browser.close()
finally:
    server.shutdown()
    server.server_close()
