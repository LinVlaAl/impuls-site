"""Browser acceptance of the isolated Pages artifact, not the repository root."""
from pathlib import Path
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import json
import os
import re
import tempfile
import threading
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
site = ROOT / '_site'
assert site.joinpath('index.html').is_file(), 'Run build.py and scripts/prepare_pages.py first'
html = site.joinpath('index.html').read_text(encoding='utf-8')
for rel in set(re.findall(r'brochures/[A-Za-z0-9_-]+\.pdf', html)):
    assert site.joinpath(rel).is_file(), rel

class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass

report = []
with tempfile.TemporaryDirectory() as temp:
    Path(temp, 'impuls-site').symlink_to(site, target_is_directory=True)
    server = ThreadingHTTPServer(('127.0.0.1', 0), partial(Quiet, directory=temp))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    base = 'http://127.0.0.1:' + str(server.server_port) + '/impuls-site/'
    try:
        with sync_playwright() as pw:
            for name in ['chromium', 'firefox', 'webkit']:
                browser = getattr(pw, name).launch()
                context = browser.new_context(viewport={'width':390, 'height':844}, service_workers='allow')
                page = context.new_page()
                errors = []
                page.on('pageerror', lambda error: errors.append(str(error)))
                page.goto(base + '#survey', wait_until='networkidle')
                page.wait_for_function('navigator.serviceWorker.controller !== null')
                for path in ['tests/test_prepare_pages.py', 'docs/stage19-owner-action.md', 'js/10-surveyDraft.js', '.github/workflows/deploy.yml', 'build.py']:
                    assert context.request.get(base + path).status == 404, path
                pdf = page.evaluate("""async () => {
                    const r = await fetch('brochures/impuls_ir25_brochure.pdf');
                    return {status:r.status,prefix:(await r.text()).slice(0,5)};
                }""")
                assert pdf == {'status':200, 'prefix':'%PDF-'}, pdf
                page.wait_for_function("""async () => {
                    const keys = await caches.keys();
                    for (const key of keys) if (key.startsWith('impuls-site:')) {
                        if (await (await caches.open(key)).match(new URL('brochures/impuls_ir25_brochure.pdf', location.href))) return true;
                    }
                    return false;
                }""")
                context.set_offline(True)
                for route in ['#survey', 'index.html#survey', '?offline=stage20#survey']:
                    response = page.goto(base + route, wait_until='domcontentloaded')
                    assert response is None or response.status == 200
                    assert page.locator('#page-survey').is_visible()
                assert page.evaluate("""async () => {
                    const r = await fetch('brochures/impuls_ir25_brochure.pdf');
                    return {status:r.status,prefix:(await r.text()).slice(0,5)};
                }""") == pdf
                assert not errors, errors
                report.append({'browser':name, 'passed':True, 'private_paths_404':True, 'offline_shell':True, 'visited_pdf_offline':True, 'page_errors':errors})
                context.close()
                browser.close()
    finally:
        server.shutdown()
output = ROOT / 'artifacts/stage20/packaged-browser.json'
output.parent.mkdir(parents=True, exist_ok=True)
output.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding='utf-8')
print(json.dumps(report, ensure_ascii=False, indent=2))
