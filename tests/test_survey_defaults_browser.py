"""Clear returns every survey field to markup defaults, not session-restored values.
Run build.py first. BROWSER=chromium|firefox|webkit. No network submissions.
"""
from pathlib import Path
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread
import os
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
html = (ROOT / 'index.html').read_text(encoding='utf-8')
marker = '/* Опросный лист: локальный черновик, не отправка заявки. */'
pos = html.index(marker)
# Capture native reset semantics BEFORE simulating browser session restoration.
setup = r"""
(function () {
  var fields = Array.from(document.querySelectorAll('#page-survey .section input, #page-survey .section select, #page-survey .section textarea')).filter(e => !e.closest('#submit-section'));
  function value(e) { return e.type === 'checkbox' || e.type === 'radio' ? e.checked : e.tagName === 'SELECT' ? Array.from(e.options, o => o.selected) : e.value; }
  var reference = document.createElement('form');
  fields.forEach(e => reference.appendChild(e.cloneNode(true)));
  reference.reset();
  window.__surveyMarkupDefaults = Array.from(reference.children, value);
  window.__surveyFieldCount = fields.length;
  window.__surveyKinds = Array.from(new Set(fields.map(e => e.tagName === 'SELECT' ? 'select' : e.tagName === 'TEXTAREA' ? 'textarea' : e.type)));
  fields.forEach(function (e, i) {
    if (e.type === 'checkbox' || e.type === 'radio') e.checked = !e.defaultChecked;
    else if (e.tagName === 'SELECT') { if (e.options.length > 1) e.selectedIndex = (e.selectedIndex + 1) % e.options.length; }
    else if (e.type === 'email') e.value = 'restored@example.com';
    else if (e.type === 'number') e.value = '123';
    else e.value = 'RESTORED PRIVATE TEXT ' + i;
  });
})();
"""
html = html[:pos] + setup + html[pos:]

class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args): pass
    def do_GET(self):
        if self.path.split('?')[0] != '/':
            self.send_error(404); return
        self.send_response(200)
        self.send_header('Content-Type', 'text/html; charset=utf-8')
        self.end_headers(); self.wfile.write(html.encode('utf-8'))

values = r"""() => Array.from(document.querySelectorAll('#page-survey .section input, #page-survey .section select, #page-survey .section textarea')).filter(e => !e.closest('#submit-section')).map(e => e.type === 'checkbox' || e.type === 'radio' ? e.checked : e.tagName === 'SELECT' ? Array.from(e.options, o => o.selected) : e.value)"""
server = ThreadingHTTPServer(('127.0.0.1', 0), Handler)
Thread(target=server.serve_forever, daemon=True).start()
try:
    with sync_playwright() as pw:
        name = os.environ.get('BROWSER', 'chromium')
        browser = getattr(pw, name).launch(headless=True, **({'args': ['--no-sandbox']} if name == 'chromium' else {}))
        page = browser.new_page()
        errors = []; page.on('pageerror', lambda e: errors.append(str(e)))
        page.goto(f'http://127.0.0.1:{server.server_port}/#survey')
        assert page.locator('#sec-1 input[type=email]').input_value() == 'restored@example.com'
        expected = page.evaluate('window.__surveyMarkupDefaults')
        assert page.evaluate(values) != expected, 'restoration setup must change fields'
        # Save a draft and plant unrelated storage entries; clear must preserve them.
        page.locator('#sec-12 textarea').fill('NEW PRIVATE TEXT')
        # A user click blurs textarea and fires change: flush it before snapshot.
        page.locator('#sec-12 textarea').blur()
        saved = page.evaluate("localStorage.getItem('impul_survey_draft_v1')")
        assert saved is not None
        untouched = page.evaluate("""() => {
          localStorage.setItem('impul_site_cart_v1', JSON.stringify([{model:'test-preserve-cart',qty:2}]));
          localStorage.setItem('survey-test-unrelated-setting', 'preserve-setting');
          return Object.fromEntries(Object.keys(localStorage).filter(k=>k!=='impul_survey_draft_v1').map(k=>[k, localStorage.getItem(k)]));
        }""")
        before = page.evaluate(values)
        page.once('dialog', lambda d: d.dismiss())
        page.locator('#surveyDraftClear').click()
        assert page.evaluate(values) == before, 'cancel changed fields'
        assert page.evaluate("localStorage.getItem('impul_survey_draft_v1')") == saved, 'cancel changed draft'
        page.once('dialog', lambda d: d.accept())
        page.locator('#surveyDraftClear').click()
        assert page.evaluate(values) == expected, 'clear differs from native HTML reset'
        assert page.evaluate("localStorage.getItem('impul_survey_draft_v1')") is None
        after = page.evaluate("""() => Object.fromEntries(Object.keys(localStorage).map(k=>[k,localStorage.getItem(k)]))""")
        assert after == untouched, 'clear changed cart or unrelated settings'
        assert not errors, errors
        # Editing after clear starts a fresh draft, without resurrecting old values.
        page.locator('#sec-12 textarea').fill('AFTER CLEAR')
        fresh = page.evaluate("JSON.parse(localStorage.getItem('impul_survey_draft_v1'))")
        assert fresh and fresh['version'] == 1
        assert 'RESTORED PRIVATE TEXT' not in str(fresh)
        assert 'restored@example.com' not in str(fresh)
        print('PASS', name, 'fields=', page.evaluate('window.__surveyFieldCount'), 'kinds=', page.evaluate('window.__surveyKinds'), 'native defaults; cancel; unrelated storage; fresh draft; no pageerror')
        browser.close()
finally:
    server.shutdown(); server.server_close()
