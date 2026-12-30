"""Functional browser regressions. Requires playwright and its Chromium browser.
Run: python tests/test_calculators_browser.py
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
        assert page.locator('#page-eng').is_visible()
        def fill(id, value):
            page.locator('#' + id).evaluate('(el, v) => { el.value = v; el.dispatchEvent(new Event("input", {bubbles:true})); }', str(value))
        def click(id):
            page.locator('#' + id).evaluate('(el) => el.click()')
        def text(id):
            return page.locator('#' + id).text_content()
        def numbers(id):
            return [float(s.replace(',', '.')) for s in re.findall(r'[-−]?\d+(?:[.,]\d+)?', text(id).replace('\xa0', '').replace('\u202f', ''))]
        page.locator('a.nav-link[href="#select"]').click()
        page.wait_for_function("() => location.hash === '#select' && !document.querySelector('#page-select').hidden")
        assert page.locator('#page-select').is_visible()
        fill('selLoad', 45)
        fill('selDt', '')
        click('selGo')
        assert 'перепад воздуха Δt' in text('selWarnings'), text('selWarnings')
        assert page.locator('#selRows tr').count() == 0
        fill('selDt', 10); fill('selTemp', ''); click('selGo')
        assert 'целевая температура' in text('selWarnings'), text('selWarnings')
        fill('selTemp', 24); fill('selHum', ''); click('selGo')
        assert 'целевая влажность' in text('selWarnings'), text('selWarnings')
        fill('selHum', 50); fill('selMargin', ''); click('selGo')
        assert 'запас по мощности' in text('selWarnings'), text('selWarnings')
        fill('selMargin', -5); click('selGo')
        assert 'запас по мощности' in text('selWarnings'), text('selWarnings')
        assert page.locator('#selRows tr').count() == 0
        fill('selMargin', 10); fill('selHum', 101); click('selGo')
        assert 'целевая влажность' in text('selWarnings'), text('selWarnings')
        assert page.locator('#selRows tr').count() == 0
        fill('selHum', 50); fill('selDt', 10); fill('selMargin', 10); click('selGo')
        assert page.locator('#selRows tr').count() > 0
        assert 'Рекомендация:' in text('selBest') or 'нет модели' in text('selBest')
        # A model that passes airflow but fails sensible capacity must not be marked as suitable in the printable technical sheet.
        fill('selPlacement', 'room'); fill('selSeries', 'S'); fill('selLoad', 5.6); fill('selShr', 1.0); fill('selRed', 'N'); fill('selVolt', 'any'); fill('selMargin', 0); fill('selDt', 10)
        click('selGo')
        rows = page.locator('#selRows tr')
        assert rows.count() > 0
        assert 'мало явной' in rows.first.text_content(), rows.first.text_content()
        page.evaluate('window.print = () => {}')
        click('selPdfBtn')
        printable = page.locator('#printDoc').text_content()
        assert 'недостаточная явная холодопроизводительность' in printable, printable
        assert '✓ подходит' not in printable, printable
        page.locator('a.nav-link[href="#eng"]').click()
        page.wait_for_function("() => location.hash === '#eng' && !document.querySelector('#page-eng').hidden")
        assert page.locator('#page-eng').is_visible()
        fill('engKvsQ', 10); fill('engKvsK', 10); click('engKvsGoK')
        assert '100 кПа' in text('engKvsOut'), text('engKvsOut')
        fill('engKvsQ', 1000); fill('engKvsDp', 0.1); click('engKvsGoQ')
        assert 'выше ряда' in text('engKvsOut')
        for id, value in [('engFreeQ',100), ('engFreeCop',4), ('engFreeH7',1000), ('engFreeH10',0), ('engFreeH13',0), ('engFreeH16',0), ('engFreeF',8), ('engFreeTar',8)]:
            fill(id,value)
        click('engFreeGo')
        assert numbers('engFreeOut')[:6] == [100000,25000,11,23000,2000,184000], text('engFreeOut')
        fill('engFreeH7',-1); click('engFreeGo'); assert 'неотрицательными' in text('engFreeOut')
        fill('engFreeH7',8761); click('engFreeGo'); assert 'не более 8760' in text('engFreeOut')
        fill('engPumpDp',0); fill('engPumpH',10)
        page.locator('#engPumpLoop').select_option('closed',force=True); click('engPumpGo'); assert numbers('engPumpOut')[0] == 0
        page.locator('#engPumpLoop').select_option('open',force=True); click('engPumpGo'); assert numbers('engPumpOut')[0] == 10
        fill('xsAshT',24); fill('xsAshH',50); click('xsAshGo')
        assert 'не заключение о соответствии' in text('xsAshOut')
        assert 'Условия соответствуют' not in text('xsAshOut')
        fill('xsAshH',101); click('xsAshGo'); assert 'от 0 до 100' in text('xsAshOut')
        fill('xsElP',10); page.locator('#xsElV').select_option('220',force=True); fill('xsElL',100); click('xsElGo')
        assert 'превышает 5' in text('xsElOut'), text('xsElOut')
        fill('xsElL',-1); click('xsElGo'); assert 'неотрицательную длину' in text('xsElOut')
        fill('xsElP',200); fill('xsElL',20); click('xsElGo'); assert 'Ток вне таблицы' in text('xsElOut')
        page.locator('#impLatMode').select_option('coil',force=True); fill('impLatTp',10); fill('impLatF',0.1); click('impLatGo')
        assert text('impLatOut').strip() and 'NaN' not in text('impLatOut')
        result = page.evaluate("""() => {
            let old = Math.random; Math.random = () => .99999;
            QUIZ_STATE.si = -1; let first = quizShufflePick();
            let n = QUIZ_SETS.length; QUIZ_STATE.si = n - 1;
            let next = quizShufflePick(); Math.random = old;
            return [first === n - 1, next !== n - 1];
        }""")
        assert result == [True,True], result
        assert not errors, errors
        browser.close()
        print('PASS: Kvs units/overflow, free-cooling reference/invalid hours, pump circuits, bounded ASHRAE labels, cable warnings/input, coil smoke check, quiz sampling; no browser JS errors')
finally:
    server.shutdown()
