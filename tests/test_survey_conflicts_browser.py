"""Draft concurrency and failure cases. Requires Playwright Chromium.
Uses synthetic delayed/absent storage events for deterministic conflict checks.
"""
from pathlib import Path
from functools import partial
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from threading import Thread
from playwright.sync_api import sync_playwright
import os
ROOT = Path(__file__).resolve().parents[1]
KEY = 'impul_survey_draft_v1'
class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *args): pass
server = ThreadingHTTPServer(('127.0.0.1', 0), partial(Quiet, directory=str(ROOT)))
Thread(target=server.serve_forever, daemon=True).start()
url = os.environ.get('IMPUL_TEST_URL', f'http://127.0.0.1:{server.server_port}/')
try:
    with sync_playwright() as pw:
        browser = pw.chromium.launch(headless=True, args=['--no-sandbox'])
        def setup():
            ctx = browser.new_context(reduced_motion='reduce')
            page = ctx.new_page()
            page.goto(url + '#survey'); page.wait_for_load_state('networkidle')
            page.locator('#sec-12 textarea').fill('Исходные данные')
            page.locator('#sec-12 textarea').blur()
            return ctx, page
        # Real second-tab change: save and clear must preserve newer persisted data.
        ctx, a = setup(); b = ctx.new_page()
        b.goto(url + '#survey'); b.wait_for_load_state('networkidle')
        b.locator('#sec-12 textarea').fill('Новая версия из второй вкладки')
        a.wait_for_function("document.getElementById('surveyDraftStatus').textContent.includes('приостановлены')")
        newer = b.evaluate('(key) => localStorage.getItem(key)', KEY)
        a.locator('#sec-12 textarea').fill('Несохранённая правка старой вкладки')
        dialogs = []; a.on('dialog', lambda d: (dialogs.append(d.message), d.dismiss()))
        a.locator('#surveyDraftClear').click()
        assert not dialogs
        assert a.evaluate('(key) => localStorage.getItem(key)', KEY) == newer
        assert a.locator('#sec-12 textarea').input_value() == 'Несохранённая правка старой вкладки'
        print('PASS: real cross-tab conflict blocks save and destructive clear')
        ctx.close()
        # Same-document storage write emits no storage event; simulate event latency.
        for action in ['save', 'clear']:
            ctx, a = setup()
            a.evaluate("key => { const d = JSON.parse(localStorage.getItem(key)); d.savedAt = 'newer'; localStorage.setItem(key, JSON.stringify(d)); }", KEY)
            newer = a.evaluate('(key) => localStorage.getItem(key)', KEY)
            if action == 'save': a.locator('#sec-12 textarea').fill('Попытка перезаписи')
            else:
                a.once('dialog', lambda d: d.accept())
                a.locator('#surveyDraftClear').click()
            assert a.evaluate('(key) => localStorage.getItem(key)', KEY) == newer
            assert 'приостановлены' in a.locator('#surveyDraftStatus').inner_text()
            print('PASS: pre-write comparison protects ' + action + ' without storage event')
            ctx.close()
        # Failure to delete must preserve both displayed and persisted data.
        ctx, a = setup(); raw = a.evaluate('(key) => localStorage.getItem(key)', KEY)
        a.evaluate("() => { Storage.prototype.removeItem = function(k) { if(k === 'impul_survey_draft_v1') throw new DOMException('Denied','SecurityError'); }; }")
        a.once('dialog', lambda d: d.accept()); a.locator('#surveyDraftClear').click()
        assert 'Не удалось удалить' in a.locator('#surveyDraftStatus').inner_text()
        assert a.locator('#sec-12 textarea').input_value() == 'Исходные данные'
        assert a.evaluate('(key) => localStorage.getItem(key)', KEY) == raw
        print('PASS: removal failure preserves fields and draft'); ctx.close()
        # Corrupt but readable draft can be replaced only after explicit user input.
        ctx, a = setup(); a.evaluate('(key) => localStorage.setItem(key, "{broken")', KEY)
        a.reload(); a.wait_for_load_state('networkidle')
        assert 'Не удалось восстановить' in a.locator('#surveyDraftStatus').inner_text()
        a.locator('#sec-12 textarea').fill('Новый черновик')
        a.reload(); a.wait_for_load_state('networkidle')
        assert a.locator('#sec-12 textarea').input_value() == 'Новый черновик'
        print('PASS: corrupt draft recovery after user input'); ctx.close()
        browser.close()
finally:
    server.shutdown()
