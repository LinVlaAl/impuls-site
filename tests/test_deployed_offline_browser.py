#!/usr/bin/env python3
"""Read-only acceptance of published HTML, worker and offline draft in Chromium.
Uses temporary browser profiles; does not send forms or modify server data.
Requires playwright and its Chromium installation.
"""
from pathlib import Path
from urllib.request import Request, urlopen
from urllib.parse import urljoin
import argparse, hashlib, json, time
from playwright.sync_api import sync_playwright
ROOT = Path(__file__).resolve().parents[1]

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--url', default='https://linvlaal.github.io/impuls-site/')
    p.add_argument('--report', default='docs/stage09-publication.json')
    a = p.parse_args()
    base = a.url.rstrip('/') + '/'
    report = {'url':base,'checked_at_utc':time.strftime('%Y-%m-%dT%H:%M:%SZ',time.gmtime()),'server_writes':False,'publication':{},'browser':[]}
    try:
        for rel in ['index.html','sw.js']:
            req = Request(urljoin(base,rel)+'?release_check='+str(time.time_ns()),headers={'Cache-Control':'no-cache'})
            with urlopen(req,timeout=45) as response:
                remote = response.read(); status = response.status
            local = (ROOT/rel).read_bytes()
            report['publication'][rel] = {'http_status':status,'matches_build':local==remote,'local_sha256':hashlib.sha256(local).hexdigest(),'deployed_sha256':hashlib.sha256(remote).hexdigest()}
            assert status == 200 and local == remote, rel + ': published file differs'
        with sync_playwright() as pw:
            browser = pw.chromium.launch(headless=True,args=['--no-sandbox'])
            for width,height in [(320,568),(390,844),(1440,900)]:
                ctx = browser.new_context(viewport={'width':width,'height':height},service_workers='allow',reduced_motion='reduce')
                try:
                    page = ctx.new_page(); errors = []
                    page.on('pageerror',lambda e: errors.append(str(e)))
                    page.goto(base+'#survey',wait_until='networkidle',timeout=60000)
                    page.evaluate('navigator.serviceWorker.ready')
                    page.wait_for_function('!!navigator.serviceWorker.controller',timeout=30000)
                    marker = 'Проверка офлайн-черновика этапа 09 '+str(width)
                    field = page.locator('#sec-12 textarea')
                    field.fill(marker); field.blur()
                    page.wait_for_function("m => (localStorage.getItem('impul_survey_draft_v1') || '').includes(m)",arg=marker)
                    pdf = page.evaluate("""async () => {
                      const r = await fetch('brochures/impuls_ir25_brochure.pdf');
                      return {status:r.status,prefix:(await r.text()).slice(0,5)};
                    }""")
                    assert pdf == {'status':200,'prefix':'%PDF-'}, pdf
                    page.wait_for_function("""async () => {
                      const k = (await caches.keys()).find(k=>k.startsWith('impuls-site:'));
                      return k && !!(await (await caches.open(k)).match(new URL('brochures/impuls_ir25_brochure.pdf',location.href)));
                    }""")
                    page.goto(base+'?acceptance=09#survey',wait_until='networkidle')
                    assert field.input_value() == marker
                    cache = page.evaluate("""async () => {
                      const keys = (await caches.keys()).filter(k=>k.startsWith('impuls-site:'));
                      const entries = [];
                      for(const k of keys) entries.push(...(await (await caches.open(k)).keys()).map(r=>r.url));
                      return {keys,entries};
                    }""")
                    assert len(cache['keys']) == 1, cache
                    assert sum(u.endswith('/index.html') for u in cache['entries']) == 1, cache
                    assert not any('?' in u for u in cache['entries']), cache
                    ctx.set_offline(True)
                    for rel in ['index.html#survey','#survey','?offline=09#survey']:
                        page.goto(base+rel,wait_until='domcontentloaded',timeout=30000)
                        assert field.input_value() == marker, rel
                    offline_pdf = page.evaluate("""async () => {
                      const r=await fetch('brochures/impuls_ir25_brochure.pdf');
                      return {status:r.status,prefix:(await r.text()).slice(0,5)};
                    }""")
                    assert offline_pdf == pdf
                    assert not errors, errors
                    item = {'viewport':[width,height],'worker_controls_page':True,'draft_restored_offline':True,'offline_root_index_query':True,'visited_pdf_offline':True,'canonical_shell_cache':cache,'page_errors':errors}
                    report['browser'].append(item)
                    print('PASS public browser',width,height,flush=True)
                finally:
                    ctx.close()
            browser.close()
        report['passed'] = True
    except Exception as exc:
        report['passed'] = False
        report['error'] = str(exc)
        raise
    finally:
        out = ROOT/a.report; out.parent.mkdir(parents=True,exist_ok=True)
        out.write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
        print(json.dumps(report,ensure_ascii=False,indent=2))

if __name__ == "__main__":
    main()
