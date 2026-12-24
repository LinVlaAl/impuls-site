"""Browser regression checks for valve sizing, density and numeric limits."""
from pathlib import Path
from functools import partial
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from threading import Thread
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *args): pass
server = ThreadingHTTPServer(('127.0.0.1', 0), partial(Quiet, directory=str(ROOT)))
Thread(target=server.serve_forever, daemon=True).start()
try:
    with sync_playwright() as pw:
        browser = pw.chromium.launch(headless=True, args=['--no-sandbox'])
        page = browser.new_page()
        errors = []
        page.on('pageerror', lambda e: errors.append(str(e)))
        page.goto(f'http://127.0.0.1:{server.server_port}/#eng')
        page.wait_for_load_state('networkidle')
        defaults = {'engKvsQ':10, 'engKvsDp':1, 'engKvsK':10, 'engKvsSg':1}
        def fill(id, value):
            page.locator('#' + id).evaluate('(el, v) => { el.value = v; }', str(value))
        def reset():
            for id, value in defaults.items(): fill(id,value)
        def run(mode='K'):
            page.locator('#engKvsGo' + mode).evaluate('(el) => el.click()')
            r = page.locator('#engKvsOut').text_content()
            assert 'NaN' not in r and 'Infinity' not in r, r
            return r.replace('\u00a0', ' ').replace('\u202f', ' ')
        reset(); r = run(); assert '1,000 бар (100 кПа)' in r, r
        r = run('Q'); assert '10,000 м³/ч' in r and 'ряда — 10.' in r, r
        fill('engKvsSg',1.21); r = run(); assert '1,210 бар (121 кПа)' in r, r
        r = run('Q'); assert '11,000 м³/ч' in r and 'ряда — 16.' in r, r
        print('REFERENCE: Q=10, Kvs=10, s=1 -> 1 bar / 100 kPa; s=1.21 -> 1.21 bar / 121 kPa; required Kv=11 / next row=16')
        fill('engKvsQ',0); assert '0,000 бар (0 кПа)' in run()
        assert 'должны быть положительными' in run('Q')
        reset(); fill('engKvsQ',1000); fill('engKvsDp',0.1); assert 'выше ряда' in run('Q')
        for mode, ids in [('Q',['engKvsQ','engKvsDp','engKvsSg']), ('K',['engKvsQ','engKvsK','engKvsSg'])]:
            for id in ids:
                for invalid in ['',-1,'1e309']:
                    reset(); fill(id,invalid); assert 'Заполните используемые поля' in run(mode), (mode,id,invalid)
        for mode,id in [('Q','engKvsQ'),('Q','engKvsDp'),('Q','engKvsSg'),('K','engKvsK'),('K','engKvsSg')]:
            reset(); fill(id,0); assert 'должны быть положительными' in run(mode), (mode,id)
        reset(); fill('engKvsDp',''); assert '1,000 бар' in run()
        reset(); fill('engKvsK',''); assert '10,000 м³/ч' in run('Q')
        reset(); fill('engKvsQ','1e308'); assert 'вне численного диапазона' in run()
        fill('engKvsDp','1e-300'); assert 'вне численного диапазона' in run('Q')
        reset(); fill('engKvsQ','1e-300'); assert 'вне численного диапазона' in run()
        assert not errors, errors
        browser.close()
        print('PASS: density correction; Kv/Kvs labels; row overflow; zeros; directional validation; empty/negative/nonfinite; arithmetic limits; no JS errors')
finally:
    server.shutdown()
