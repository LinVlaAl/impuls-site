"""Browser regression checks for pump inputs, physics and operating-time limits."""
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
        defaults = {'engPumpG':17.2, 'engPumpDp':80, 'engPumpH':5, 'engPumpEta':0.65, 'engPumpRho':998, 'engPumpHours':8760}
        def fill(id, value):
            page.locator('#' + id).evaluate('(el, v) => { el.value = v; }', str(value))
        def run():
            page.locator('#engPumpGo').evaluate('(el) => el.click()')
            r = page.locator('#engPumpOut').text_content()
            assert 'NaN' not in r and 'Infinity' not in r, r
            return r.replace('\u00a0', ' ').replace('\u202f', ' ')
        def reset(loop='closed'):
            for id, value in defaults.items(): fill(id,value)
            page.locator('#engPumpLoop').select_option(loop, force=True)
        reset(); r = run()
        assert all(v in r for v in ['8,2 м', '0,38 кВт', '0,59 кВт', '5 151,2 кВт·ч']), r
        print('REFERENCE closed: H=8.2 m; hydraulic=0.38 kW; electric=0.59 kW; annual=5151.2 kWh')
        fill('engPumpH',500); assert run() == r
        fill('engPumpRho',1100); r = run(); assert '7,4 м' in r and '0,59 кВт' in r, r
        reset('open'); r = run(); assert '13,2 м' in r and '0,62 кВт' in r and '0,95 кВт' in r, r
        fill('engPumpHours',0); assert '0,0 кВт·ч' in run()
        fill('engPumpHours',0.5); assert '0,5 кВт·ч' in run()
        fill('engPumpHours',8784); assert 'Энергия за 8 784,0 ч' in run()
        fill('engPumpHours',8784.1); assert 'от 0 до 8784' in run()
        for id in defaults:
            for invalid in ['', -1, '1e309']:
                reset(); fill(id,invalid); assert 'Заполните все поля' in run(), (id,invalid)
        for id in ['engPumpG','engPumpRho','engPumpEta']:
            reset(); fill(id,0); assert 'должны быть положительными' in run(), id
        reset(); fill('engPumpEta',1.01); assert 'общий КПД' in run() and 'более 0' in run()
        reset(); fill('engPumpEta',1); assert '0,38 кВт' in run()
        reset(); fill('engPumpDp',0); assert '0,0 м' in run() and '0,00 кВт' in run()
        reset('open'); fill('engPumpDp',0); assert '5,0 м' in run()
        reset(); fill('engPumpG','1e308'); fill('engPumpDp','1e308'); assert 'вне численного диапазона' in run()
        assert not errors, errors
        browser.close()
        print('PASS: closed/open; density; efficiency; zero/fractional/leap-year hours; empty/negative/nonfinite; overflow; no JS errors')
finally:
    server.shutdown()
