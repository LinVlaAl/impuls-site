"""Browser regression for the bounded expansion-vessel estimate.
Requires playwright and Chromium. Run after python build.py.
"""
from pathlib import Path
import functools
import http.server
import re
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
        def run():
            page.locator('#engExpGo').evaluate('(el) => el.click()')
            return page.locator('#engExpOut').text_content()
        def reset():
            for id, value in [('engExpV', 500), ('engExpDt', 20), ('engExpP0', 1.5), ('engExpPv', 4)]:
                fill(id, value)
            page.locator('#engExpFl').select_option('0.00026')
        def volume(result):
            m = re.search(r'запасом 10 %\): ([\d\s.,]+) л', result)
            assert m, result
            return float(re.sub(r'\s+', '', m.group(1)).replace(',', '.'))
        reset()
        result = run()
        expected = 1.1 * 500 * 0.00026 * 20 * (4 + 1.01325) / (4 - 1.5)
        assert abs(volume(result) - expected) <= 0.051, result
        assert 'предзаряд' in result and 'ниже настройки' in result, result
        print('PASS: absolute-pressure reference, output =', volume(result), 'L')
        for fluid in ['0.00034', '0.00042']:
            reset(); page.locator('#engExpFl').select_option(fluid)
            assert abs(volume(run()) - 1.1 * 500 * float(fluid) * 20 * 5.01325 / 2.5) <= 0.051
        reset(); fill('engExpP0', 0); assert volume(run()) > 0
        for id, value in [('engExpV', ''), ('engExpDt', ''), ('engExpP0', ''), ('engExpPv', ''), ('engExpV', 0), ('engExpDt', -1), ('engExpP0', -1), ('engExpPv', 1.5), ('engExpPv', 1)]:
            reset(); fill(id, value); assert 'Заполните все поля' in run(), (id, value)
        reset(); fill('engExpFl', 'invalid'); assert 'Заполните все поля' in run()
        assert 'бар изб.' in page.locator('#engExpPv').evaluate('(el) => el.parentElement.textContent')
        assert page.locator('label[for="engExpFl"]').count() == 1
        assert not errors, errors
        browser.close()
    print('PASS: glycols, zero gauge pressure, empty/invalid inputs, labels; no pageerror')
finally:
    server.shutdown()
    server.server_close()
