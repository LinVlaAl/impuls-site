"""Survey draft persistence acceptance. Requires Playwright Chromium."""
from pathlib import Path
from functools import partial
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from threading import Thread
from playwright.sync_api import sync_playwright
import os
ROOT = Path(__file__).resolve().parents[1]
class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *args): pass
server = ThreadingHTTPServer(('127.0.0.1', 0), partial(Quiet, directory=str(ROOT)))
Thread(target=server.serve_forever, daemon=True).start()
url = os.environ.get('IMPUL_TEST_URL', f'http://127.0.0.1:{server.server_port}/')
try:
    with sync_playwright() as pw:
        browser = pw.chromium.launch(headless=True, args=['--no-sandbox'])
        for width, height in [(320,568), (390,844), (1440,900)]:
            ctx = browser.new_context(viewport={'width':width,'height':height}, reduced_motion='reduce')
            page = ctx.new_page()
            errors = []
            page.on('pageerror', lambda e: errors.append(str(e)))
            page.goto(url + '#survey'); page.wait_for_load_state('networkidle')
            assert page.locator('#surveyDraftStatus').count() == 1
            page.locator('#sec-1 input[type=email]').fill('draft@example.com')
            page.locator('#sec-12 textarea').fill('Сохранить комментарий')
            page.locator('#sec-6 .checks input[type=checkbox]').first.check()
            page.locator('a.nav-link[href="#products"]').click()
            page.locator('#page-products .add-cart-btn').first.click()
            page.locator('#optQty').fill('2')
            page.locator('#optNote').fill('Комплектация черновика')
            page.locator('#optAdd').click(); page.locator('#cartToSurvey').click()
            snapshot = page.locator('#surveyCartSnapshot').input_value()
            assert 'Комплектация черновика' in snapshot
            page.reload(); page.wait_for_load_state('networkidle')
            assert 'восстановлен' in page.locator('#surveyDraftStatus').inner_text()
            assert page.locator('#sec-12 textarea').input_value() == 'Сохранить комментарий'
            assert page.locator('#sec-1 input[type=email]').input_value() == 'draft@example.com'
            assert page.locator('#sec-6 .checks input[type=checkbox]').first.is_checked()
            assert page.locator('#surveyCartSnapshot').input_value() == snapshot
            page.locator('#cartBtn').click()
            page.locator('#cartOverlay input[type=number]').first.fill('3')
            page.locator('#cartClose').click()
            assert 'Корзина изменилась' in page.locator('#surveySnapshotStatus').inner_text()
            assert page.locator('#surveyCartSnapshot').input_value() == snapshot
            page.reload(); page.wait_for_load_state('networkidle')
            page.locator('#cartBtn').click(); page.locator('#cartToSurvey').click()
            assert 'соответствует' in page.locator('#surveySnapshotStatus').inner_text()
            snapshot = page.locator('#surveyCartSnapshot').input_value()
            page.reload(); page.wait_for_load_state('networkidle')
            assert page.locator('#surveyCartSnapshot').input_value() == snapshot
            page.once('dialog', lambda d: d.dismiss())
            page.locator('#surveyDraftClear').click()
            assert page.locator('#surveyCartSnapshot').input_value() == snapshot
            cart = page.evaluate("localStorage.getItem('impul_site_cart_v1')")
            page.once('dialog', lambda d: d.accept())
            page.locator('#surveyDraftClear').click()
            assert page.locator('#surveyCartSnapshot').input_value() == ''
            assert page.locator('#sec-12 textarea').input_value() == ''
            assert page.locator('#sec-1 input[type=email]').input_value() == ''
            assert page.evaluate("localStorage.getItem('impul_survey_draft_v1')") is None
            assert page.evaluate("localStorage.getItem('impul_site_cart_v1')") == cart
            page.reload(); page.wait_for_load_state('networkidle')
            assert page.locator('#sec-12 textarea').input_value() == ''
            assert page.evaluate('document.documentElement.scrollWidth <= document.documentElement.clientWidth+1')
            assert not errors, errors
            print(f'PASS {width}: restore; stale snapshot; retransfer; clear/cancel; reload; layout')
            ctx.close()
        browser.close()
finally:
    server.shutdown()
