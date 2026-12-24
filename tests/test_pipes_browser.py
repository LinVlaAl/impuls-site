"""Browser checks for bounded water/glycol pipe sizing. Run after build.py."""
from pathlib import Path
import functools
import http.server
import math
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
            page.locator('#engPipeGo').evaluate('(el) => el.click()')
            return page.locator('#engPipeOut').text_content()
        def reset():
            for id, value in [('engPipeQ',100),('engPipeDt',5),('engPipeL',50),('engPipeN90',8),('engPipeNT',2),('engPipeKv',5)]:
                fill(id,value)
            page.locator('#engPipeFl').select_option('998,4187,0.001')
        def loss(result):
            m = re.search(r'Итого Δp сети: ([\d\s.,]+) кПа', result)
            assert m, result
            return float(re.sub(r'\s+', '', m.group(1)).replace(',', '.'))
        reset(); result = run()
        m = 100 / (4.187 * 5); v = m / 998 / (math.pi * .0535**2 / 4)
        reynolds = 998*v*.0535/.001
        friction = (-1.8*math.log10(6.9/reynolds))**-2
        expected = (friction*50/.0535 + 8*.9+2*1.8+5)*998*v*v/2000
        assert 'DN50' in result and abs(loss(result)-expected) <= .051, result
        print('PASS: DN50 smooth-pipe reference:', loss(result), 'kPa')
        for fluid in ['1032,3650,0.0032','1075,3260,0.0065']:
            reset(); page.locator('#engPipeFl').select_option(fluid)
            assert loss(run()) > 0
        reset(); fill('engPipeQ',.1); assert 'Ламинарный режим' in run()
        reset(); fill('engPipeQ',1.2); assert 'Переходный режим' in run() and 'Итого Δp' not in run()
        reset(); fill('engPipeQ',10000); r = run()
        assert 'Подбор не выполнен' in r and 'Итого Δp' not in r and 'Потери трения:' not in r, r
        for id in ['engPipeQ','engPipeDt','engPipeL','engPipeN90','engPipeNT','engPipeKv']:
            reset(); fill(id,''); assert 'Заполните все поля' in run(),id
        for id,value in [('engPipeQ',0),('engPipeDt',0),('engPipeL',0),('engPipeN90',-1),('engPipeNT',.5),('engPipeKv',-1)]:
            reset(); fill(id,value); assert 'Заполните все поля' in run(),(id,value)
        reset(); fill('engPipeFl','invalid'); assert 'Заполните все поля' in run()
        reset(); fill('engPipeN90',0); fill('engPipeNT',0); fill('engPipeKv',0)
        first=loss(run()); fill('engPipeL',100); assert abs(loss(run())-2*first)<=.15
        assert page.locator('label[for="engPipeFl"]').count()==1
        assert 'полную длину' in page.locator('#engPipeOut').evaluate('(el)=>el.nextElementSibling.textContent')
        assert not errors,errors
        browser.close()
    print('PASS: glycols, laminar/transition, overflow row, empty/invalid fields, length scaling; no JS errors')
finally:
    server.shutdown(); server.server_close()
