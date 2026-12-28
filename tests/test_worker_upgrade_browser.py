"""Real persistent Chromium migration with the historical stage07 worker.
Controlled localhost origin, actual current app, no submissions or production writes.
"""
from pathlib import Path
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread
from urllib.parse import urlsplit
import json, tempfile, socket
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[1]
OLD=(ROOT/'tests/fixtures/sw-before-shell-versioning.js').read_bytes()
NEW=(ROOT/'sw.js').read_bytes()
HTML=(ROOT/'index.html').read_bytes()
state={'generation':'old','fail_shell':False,'offline':False}
report={'environment':'controlled localhost; persistent Chromium profiles',
        'historical_worker_commit':'6d11aa25db1037024272bd9c6c48b08d6b7025d0',
        'app_base_commit':'e76cbe74ab63db94bc5bea16666ea65c6bc28353',
        'production_modified':False,'form_submissions':False,'scenarios':[]}
class Handler(BaseHTTPRequestHandler):
 def log_message(self,*a): pass
 def do_GET(self):
  if state['offline']:
   self.close_connection=True
   self.connection.shutdown(socket.SHUT_RDWR);self.connection.close();return
  path=urlsplit(self.path).path
  if path=='/observer': body,mime=b'<!doctype html><title>Migration observer</title>','text/html'
  elif path=='/impuls-site/sw.js': body,mime=(OLD if state['generation']=='old' else NEW),'application/javascript'
  elif path in ['/impuls-site/','/impuls-site/index.html']:
   if state['fail_shell']:
    self.send_error(503);return
   body,mime=HTML,'text/html; charset=utf-8'
  elif path.startswith('/impuls-site/brochures/'):
   p=ROOT/'brochures'/Path(path).name
   if not p.is_file(): self.send_error(404);return
   body,mime=p.read_bytes(),'application/pdf'
  else: self.send_error(404);return
  self.send_response(200);self.send_header('Content-Type',mime)
  self.send_header('Cache-Control','no-store');self.end_headers();self.wfile.write(body)
server=ThreadingHTTPServer(('127.0.0.1',0),Handler)
Thread(target=server.serve_forever,daemon=True).start()
base=f'http://127.0.0.1:{server.server_port}/impuls-site/'
cache_js="""async () => { const out={}; for(const k of await caches.keys()) out[k]=(await (await caches.open(k)).keys()).map(r=>r.url);return out;}"""
update_js="""async () => {
 const reg=await navigator.serviceWorker.getRegistration();
 const done=new Promise(resolve=>reg.addEventListener('updatefound',()=>{
  const w=reg.installing;w.addEventListener('statechange',()=>{
   if(w.state==='installed'||w.state==='redundant') resolve(w.state);
  });
 },{once:true}));
 await reg.update();return await done;
}"""
def wait_draft(page,marker):
 page.wait_for_function("m=>(localStorage.getItem('impul_survey_draft_v1')||'').includes(m)",arg=marker)
def capture(page):
 return page.evaluate("Object.fromEntries(['impul_survey_draft_v1','impul_site_cart_v1'].map(k=>[k,localStorage.getItem(k)]))")
def launch(pw,profile,width,height):
 return pw.chromium.launch_persistent_context(profile,headless=True,args=['--no-sandbox'],viewport={'width':width,'height':height},reduced_motion='reduce')
try:
 with sync_playwright() as pw:
  for width,height in [(390,844),(1440,900)]:
   state.update(generation='old',fail_shell=False,offline=False)
   errors=[]
   with tempfile.TemporaryDirectory(prefix='impuls-sw-migration-') as profile:
    ctx=launch(pw,profile,width,height);page=ctx.pages[0]
    page.on('pageerror',lambda e: errors.append(str(e)))
    page.goto(base+'#survey',wait_until='networkidle')
    page.evaluate("navigator.serviceWorker.register('./sw.js')")
    page.evaluate('navigator.serviceWorker.ready')
    page.wait_for_function('!!navigator.serviceWorker.controller')
    marker='Миграция рабочего профиля '+str(width)
    page.locator('#sec-12 textarea').fill(marker);page.locator('#sec-12 textarea').blur();wait_draft(page,marker)
    page.goto(base+'#products',wait_until='networkidle')
    page.locator('#page-products .add-cart-btn').first.click()
    page.locator('#optQty').fill('2');page.locator('#optNote').fill('Сохранить при обновлении')
    page.locator('#optAdd').click();page.locator('#cartToSurvey').click()
    page.wait_for_function("!!document.querySelector('#surveyCartSnapshot').value")
    wait_draft(page,'Сохранить при обновлении')
    snapshot=page.locator('#surveyCartSnapshot').input_value()
    saved=capture(page)
    page.evaluate("""async()=>{
     await(await caches.open('neighbour-app')).put('/neighbour-resource',new Response('KEEP'));
     const r=await fetch('brochures/impuls_ir25_brochure.pdf');if(!r.ok)throw Error('pdf');await r.arrayBuffer();
    }""")
    page.wait_for_function("""async()=>{const ks=await caches.keys();const k=ks.find(k=>k.endsWith('20261224-r1'));return !!(await(await caches.open(k)).match(new URL('brochures/impuls_ir25_brochure.pdf',location.href)));}""")
    # Restart browser with the SAME profile, prove worker and user data survive.
    ctx.close();ctx=launch(pw,profile,width,height);page=ctx.pages[0]
    page.on('pageerror',lambda e: errors.append(str(e)))
    page.goto(base+'#survey',wait_until='networkidle')
    page.wait_for_function('!!navigator.serviceWorker.controller')
    assert capture(page)==saved
    assert page.locator('#surveyCartSnapshot').input_value()==snapshot
    second=ctx.new_page();second.goto(base+'#survey',wait_until='networkidle')
    # Failed candidate must not replace the old active worker.
    state.update(generation='new',fail_shell=True)
    assert page.evaluate(update_js)=='redundant'
    assert page.evaluate("async()=>!(await navigator.serviceWorker.getRegistration()).waiting")
    assert any(k.endswith('20261224-r1') for k in page.evaluate(cache_js))
    state['offline']=True;ctx.set_offline(True)
    page.reload(wait_until='domcontentloaded')
    assert page.locator('#sec-12 textarea').input_value()==marker
    assert capture(page)==saved
    state['offline']=False;ctx.set_offline(False);state['fail_shell']=False
    # Successful replacement waits while old controlled tabs stay open.
    assert page.evaluate(update_js)=='installed'
    page.wait_for_function("async()=>!!(await navigator.serviceWorker.getRegistration()).waiting")
    assert second.evaluate("async()=>!!(await navigator.serviceWorker.getRegistration()).waiting")
    page.close()
    assert second.evaluate("async()=>!!(await navigator.serviceWorker.getRegistration()).waiting")
    assert capture(second)==saved
    second.close()
    # Observe activation outside the application's SW scope; do not create a new
    # controlled navigation while the last old client is still being released.
    observer=ctx.new_page();observer.goto(base.replace('/impuls-site/','/observer'))
    observer.wait_for_function("""async scope=>{const r=await navigator.serviceWorker.getRegistration(scope);return !!r&&!!r.active&&r.active.state==='activated'&&!r.waiting&&!(await caches.keys()).some(k=>k.endsWith('20261224-r1'));}""",arg=base)
    fresh=ctx.new_page();fresh.on('pageerror',lambda e: errors.append(str(e)))
    fresh.goto(base+'#survey',wait_until='networkidle')
    observer.close()
    fresh.wait_for_function("""async()=>{const r=await navigator.serviceWorker.getRegistration();return !!r.active&&r.active.state==='activated'&&navigator.serviceWorker.controller===r.active&&!r.waiting&&!(await caches.keys()).some(k=>k.endsWith('20261224-r1'));}""")
    assert capture(fresh)==saved
    assert fresh.locator('#surveyCartSnapshot').input_value()==snapshot
    assert fresh.locator('#sec-12 textarea').input_value()==marker
    caches=fresh.evaluate(cache_js)
    assert 'neighbour-app' in caches
    assert fresh.evaluate("async()=>await(await(await caches.open('neighbour-app')).match('/neighbour-resource')).text()")=='KEEP'
    own=[k for k in caches if k.startswith('impuls-site:') and ':shell-' in k]
    assert len(own)==1,caches
    obsolete=[k for k in caches if k.startswith('impuls-site:') and ':shell-' not in k]
    # Old PDFs are not inherited by the new current generation.
    assert not any('/brochures/' in u for u in caches[own[0]]),caches
    state['offline']=True;ctx.set_offline(True)
    for rel in ['index.html#survey','#survey','?migration=10#survey']:
     fresh.goto(base+rel,wait_until='domcontentloaded')
     assert capture(fresh)==saved
     assert fresh.locator('#surveyCartSnapshot').input_value()==snapshot
     assert fresh.locator('#sec-12 textarea').input_value()==marker
    assert fresh.evaluate("async()=>{try{await fetch('brochures/impuls_ir25_brochure.pdf');return false;}catch(e){return true;}}"), 'New worker must not read old-generation PDF'
    # Re-open PDF online after migration; then it is available offline again.
    state['offline']=False;ctx.set_offline(False)
    fresh.evaluate("async()=>{const r=await fetch('brochures/impuls_ir25_brochure.pdf');await r.arrayBuffer();}")
    fresh.wait_for_function("""async()=>{const k=(await caches.keys()).find(k=>k.includes(':shell-'));return !!(await(await caches.open(k)).match(new URL('brochures/impuls_ir25_brochure.pdf',location.href)));}""")
    state['offline']=True;ctx.set_offline(True)
    assert fresh.evaluate("async()=>{const r=await fetch('brochures/impuls_ir25_brochure.pdf');return (await r.text()).slice(0,5);}")=='%PDF-'
    assert not errors,errors
    report['scenarios'].append({'viewport':[width,height],'persistent_profile_restart':True,'failed_install_keeps_old_worker_and_offline_draft':True,'two_tabs_wait_for_release':True,'last_tab_close_activates_update':True,'activation_observed_outside_scope':True,'server_network_also_disabled_offline':True,'draft_cart_snapshot_byte_preserved':True,'neighbour_cache_preserved':True,'offline_root_index_query':True,'old_pdf_absent_from_current_generation':True,'old_pdf_not_used_as_fallback':True,'obsolete_cache_keys_after_inflight_requests':obsolete,'revisited_pdf_offline':True,'page_errors':errors})
    ctx.close();print('PASS migration',width,height,flush=True)
 report['passed']=True
except Exception as exc:
 report['passed']=False;report['error']=repr(exc);raise
finally:
 server.shutdown()
 (ROOT/'artifacts/migration-handover').mkdir(parents=True, exist_ok=True)
 (ROOT/'artifacts/migration-handover/results.json').write_text(json.dumps(report,ensure_ascii=False,indent=2))
 print(json.dumps(report,ensure_ascii=False,indent=2))
