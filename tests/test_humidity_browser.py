"""Browser regression for standalone humidity calculators; run after build.py."""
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
        def run(button, out):
            page.locator('#' + button).evaluate('(el) => el.click()')
            result = page.locator('#' + out).text_content()
            assert 'NaN' not in result and 'Infinity' not in result, result
            return result
        def hum(button='engHumRhGo'):
            return run(button, 'engHumOut')
        def dew():
            return run('engDewGo', 'engDewOut')
        fill('engHumT',24); fill('engHumRh',50)
        result = hum(); assert '10.85' in result and '12.9 °C' in result, result
        fill('engHumAbs',10.85); assert '50.0 %' in hum('engHumAbsGo')
        fill('engHumRh',0); assert 'конечная точка росы не определяется' in hum()
        fill('engHumAbs',0); assert 'RH ≈ 0.0' in hum('engHumAbsGo')
        for value in ['',-21,51]:
            fill('engHumT',value); assert 'диапазон' in hum()
        fill('engHumT',24)
        for value in ['',-1,101]:
            fill('engHumRh',value); assert 'Укажите RH' in hum()
        for value in ['',-1,100]:
            fill('engHumAbs',value); assert ('Укажите' if value != 100 else 'превышает насыщение') in hum('engHumAbsGo')
        fill('engDewT',24); fill('engDewRh',50); fill('engDewAbs','')
        assert '12.9 °C' in dew()
        fill('engDewRh',0); assert 'конечная точка росы не определяется' in dew()
        fill('engDewRh',0.001); assert 'вне расчётного диапазона' in dew()
        fill('engDewRh',50); fill('engDewAbs',0); assert 'конечная точка росы не определяется' in dew()
        fill('engDewAbs',-1); assert 'неотрицательную' in dew()
        fill('engDewAbs',100); assert 'превышает насыщение' in dew()
        fill('engDewAbs',''); fill('engDewT',-10); fill('engDewRh',100)
        assert '-10.0 °C' in dew() and 'инея' in dew()
        fill('engDewT',''); assert 'диапазон' in dew()
        assert not errors, errors
        browser.close()
        print('PASS: 24 C / 50 % -> 10.85 g/m3 / 12.9 C; zero, bounds, saturation, absolute-input priority, ice caveat; no JS errors')
finally:
    server.shutdown()
