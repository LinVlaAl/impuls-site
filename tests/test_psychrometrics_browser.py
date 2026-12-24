"""Browser regressions for dehumidification wording, pressure and report units."""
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
        def fill(id, value):
            page.locator('#' + id).evaluate('(el, v) => { el.value = v; el.dispatchEvent(new Event("input", {bubbles:true})); }', str(value))
        def click(id):
            page.locator('#' + id).evaluate('(el) => el.click()')
        def output():
            return page.locator('#impLatOut').text_content()
        for id, value in [('impLatL',3000), ('impLatT1',30), ('impLatRh1',50), ('impLatP',101.3), ('impLatTp',10), ('impLatF',0.1), ('impLatK',40)]:
            fill(id,value)
        page.locator('#impLatMode').select_option('coil',force=True)
        click('impLatGo')
        assert 'есть осушение' in output(), output()
        assert 'конденсации нет' not in output(), output()
        assert 'NaN' not in output() and 'Infinity' not in output()
        with page.expect_download() as downloaded:
            click('impBtnTxt')
        exported = Path(downloaded.value.path()).read_text(encoding='utf-8-sig')
        assert 'влагосодержание уменьшилось: есть осушение' in exported
        assert 'без осушения' not in exported
        fill('impLatTp',25); click('impLatGo')
        assert 'сухое охлаждение' in output(), output()
        page.locator('#impLatMode').select_option('io',force=True)
        fill('impLatT2',25); fill('impLatRh2',40); click('impLatGo')
        assert 'есть осушение' in output(), output()
        fill('impLatT2',30); fill('impLatRh2',50); click('impLatGo')
        assert 'осушения по заданным данным нет' in output(), output()
        fill('impLatRh2',80); click('impLatGo')
        assert 'увлажнение' in output(), output()
        for invalid in ['',0,-1]:
            fill('impLatP',invalid); click('impLatGo')
            assert 'положительное давление' in output(), output()
        fill('impLatP',1); click('impLatGo')
        assert 'парциальное давление' in output(), output()
        fill('impLatP',101.3); fill('impLatRh2',50)
        fill('impLatT1',-273.15); click('impLatGo')
        assert 'Температуры должны' in output(), output()
        fill('impLatT1',30)
        page.locator('#impQUnits').select_option('btu',force=True)
        fill('impQSens',34121.4); fill('impQFull',40945.68)
        fill('impQPower',1); fill('impQPowerFull',4)
        page.evaluate('window.print = () => {}')
        click('impBtnPdf')
        report = page.locator('#impReport').text_content()
        assert 'потребление внутренних: 1 кВт, полное потребление: 4 кВт' in report, report
        assert not errors, errors
        browser.close()
        print('PASS: wet coil above inlet dew point, dry coil, IO drying/no drying/humidifying, TXT, invalid pressure/temperature, PDF power units; no browser JS errors')
finally:
    server.shutdown()
