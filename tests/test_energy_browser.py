"""Browser regression for energy, envelope and condensate calculations."""
from pathlib import Path
import functools
import http.server
import threading
from playwright.sync_api import sync_playwright
ROOT = Path(__file__).resolve().parents[1]
class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass
server = http.server.ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(Quiet, directory=str(ROOT)))
threading.Thread(target=server.serve_forever, daemon=True).start()
try:
    with sync_playwright() as pw:
        browser = pw.chromium.launch(headless=True, args=['--no-sandbox'])
        page = browser.new_page()
        errors = []
        page.on('pageerror', lambda e: errors.append(str(e)))
        page.goto(f'http://127.0.0.1:{server.server_port}/#eng')
        page.wait_for_load_state('networkidle')
        def fill(id, value):
            page.locator('#' + id).evaluate('(el, v) => { el.value = v; }', str(value))
        def run(prefix):
            page.locator('#' + prefix + 'Go').evaluate('(el) => el.click()')
            result = page.locator('#' + prefix + 'Out').text_content()
            assert 'NaN' not in result and 'Infinity' not in result, result
            return result.replace('\u00a0', ' ').replace('\u202f', ' ')
        pue = {'engPueIt':1000, 'engPueCool':500, 'engPueLight':100, 'engPueOther':400, 'engPueTar':8}
        wall = {'engWallA':200, 'engWallU':0.35, 'engWallDt':10, 'engWallV':500, 'engWallN':0.5}
        drain = {'engDrainQ':5, 'engDrainH':24}
        for fields in [pue, wall, drain]:
            for id, value in fields.items(): fill(id, value)
        r = run('engPue')
        assert all(x in r for x in ['PUE: 2,00', '25,0 % от общей', '50,0 % от энергии ИТ', '4 000 ₽/год', '16 000 ₽/год']), r
        r = run('engWall'); assert '700 Вт' in r and '843 Вт' in r and '1,54 кВт' in r, r
        r = run('engDrain'); assert '7,3 л/ч' in r and '176,3 л/сутки' in r and '64,4 м³/год' in r, r
        print('REFERENCE: PUE 2.00; cooling shares 25/50 percent; envelope 700 W + 842.5 W; condensate 7.3 L/h, 176.3 L/day, 64.4 m3/year')
        for prefix, fields in [('engPue',pue), ('engWall',wall), ('engDrain',drain)]:
            for id, default in fields.items():
                for invalid in ['', -1, '1e309']:
                    fill(id,invalid); assert 'Заполните все поля' in run(prefix), (id,invalid)
                fill(id, default)
        fill('engPueIt',0); assert 'положительной' in run('engPue')
        fill('engPueIt',1000)
        for id in ['engPueCool','engPueLight','engPueOther','engPueTar']: fill(id,0)
        assert 'PUE: 1,00' in run('engPue')
        fill('engPueIt','1e308'); fill('engPueCool','1e308'); assert 'вне численного диапазона' in run('engPue')
        for id, value in wall.items(): fill(id,value)
        fill('engWallDt',0); assert '0,00 кВт' in run('engWall')
        fill('engWallDt',20); assert '3,09 кВт' in run('engWall')
        fill('engWallA','1e308'); fill('engWallU','1e308'); assert 'вне численного диапазона' in run('engWall')
        fill('engDrainQ',0); assert '0,0 л/ч' in run('engDrain')
        fill('engDrainQ',5); fill('engDrainH',0); assert '0,0 л/сутки' in run('engDrain')
        fill('engDrainH',0.5); assert '3,7 л/сутки' in run('engDrain')
        fill('engDrainH',24.1); assert 'от 0 до 24' in run('engDrain')
        fill('engDrainH',24); fill('engDrainQ','1e308'); assert 'вне численного диапазона' in run('engDrain')
        body = page.locator('#page-eng').text_content()
        assert 'общий сифон обязателен' not in body and 'PUE 1–4' not in body
        assert not errors, errors
        browser.close()
        print('PASS: all fields reject empty/negative/nonfinite; valid zeros, fractional hours, overflow, length-free boundaries; no JS errors')
finally:
    server.shutdown()
