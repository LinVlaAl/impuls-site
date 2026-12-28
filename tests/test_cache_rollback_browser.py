"""Local real-browser update and rollback; never touches GitHub or production.
The old PDF is a deliberately poisoned cache fixture, NOT a historical edition.
"""
from pathlib import Path
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread
from urllib.parse import urlsplit
import hashlib, json, tempfile
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[1]
BEFORE=ROOT/'tests/fixtures/stage25-cache-rollback'
PDF=(ROOT/'brochures/impuls_ir25_brochure.pdf').read_bytes()
state={'generation':'before','fail_shell':False,'fail_pdf':False}
versions={g:{n:(p/n).read_bytes() for n in ['index.html','sw.js']} for g,p in [('before',BEFORE),('after',ROOT)]}
assert versions['before']['sw.js']!=versions['after']['sw.js']
report={'schema':1,'environment':'loopback HTTP; persistent Chromium profile',
        'production_modified':False,'github_modified':False,'historical_pdf_tested':False,
        'pdf_fixture':'deliberately stale cache response; current PDF is the supplied project file',
        'scenarios':[],'passed':False}
class Handler(BaseHTTPRequestHandler):
 def log_message(self,*a):pass
 def do_GET(self):
  path=urlsplit(self.path).path
  if path=='/activation-observer':data,mime=b'<!doctype html><title>Activation observer</title>','text/html'
  elif path=='/impuls-site/sw.js':data,mime=versions[state['generation']]['sw.js'],'application/javascript'
  elif path in ['/impuls-site/','/impuls-site/index.html']:
   if state['fail_shell']:self.send_error(503);return
   data,mime=versions[state['generation']]['index.html'],'text/html; charset=utf-8'
  elif path=='/impuls-site/brochures/impuls_ir25_brochure.pdf':
   if state['fail_pdf']:self.send_error(503);return
   data,mime=PDF,'application/pdf'
  else:self.send_error(404);return
  self.send_response(200);self.send_header('Content-Type',mime);self.send_header('Content-Length',str(len(data)));self.send_header('Cache-Control','no-store');self.end_headers();self.wfile.write(data)
server=ThreadingHTTPServer(('127.0.0.1',0),Handler)
Thread(target=server.serve_forever,daemon=True).start()
base=f'http://127.0.0.1:{server.server_port}/impuls-site/'
prefix='impuls-site:/impuls-site/:'
key_for=lambda g:prefix+'shell-'+hashlib.sha256(versions[g]['index.html']).hexdigest()[:24]
get_data="Object.fromEntries(['impul_survey_draft_v1','impul_site_cart_v1'].map(k=>[k,localStorage.getItem(k)]))"
update="""async()=>{const r=await navigator.serviceWorker.getRegistration();await r.update();
const w=r.installing||r.waiting;if(!w)return 'none';
if(['installed','redundant'].includes(w.state))return w.state;
return await new Promise(resolve=>w.addEventListener('statechange',()=>{if(['installed','redundant'].includes(w.state))resolve(w.state);}));}"""
read_pdf="""async()=>{try{const r=await fetch('brochures/impuls_ir25_brochure.pdf');const b=await r.arrayBuffer();return {ok:r.ok,sha:Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',b))).map(x=>x.toString(16).padStart(2,'0')).join('')};}catch(e){return {ok:false};}}"""
def wait_cache(page,key):
 page.wait_for_function("""async k=>{const c=await caches.open(k);return !!await c.match(new URL('brochures/impuls_ir25_brochure.pdf',location.href));}""",arg=key)
def launch(pw,profile,width):
 return pw.chromium.launch_persistent_context(profile,headless=True,args=['--no-sandbox'],viewport={'width':width,'height':844},reduced_motion='reduce')
def activate(ctx,page,target,saved):
 state['generation']=target
 assert page.evaluate(update)=='installed'
 page.wait_for_function('async()=>!!(await navigator.serviceWorker.getRegistration()).waiting')
 # A second controlled tab holds the old worker active; no forced skipWaiting.
 other=ctx.new_page();other.goto(base+'#survey',wait_until='networkidle')
 assert other.evaluate(get_data)==saved
 page.close()
 assert other.evaluate('async()=>!!(await navigator.serviceWorker.getRegistration()).waiting')
 other.close()
 # Observe activation from outside the worker scope; the first navigation
 # must not accidentally become a client of the outgoing worker.
 page=ctx.new_page();page.goto(base.replace('/impuls-site/','/activation-observer'))
 page.wait_for_function("""async x=>{const r=await navigator.serviceWorker.getRegistration(x.base);return !!r&&!!r.active&&r.active.state==='activated'&&!r.waiting&&!r.installing&&(await caches.keys()).includes(x.key)&&!(await caches.keys()).some(k=>k.startsWith(x.prefix)&&k!==x.key);}""",arg={'base':base,'key':key_for(target),'prefix':prefix})
 page.goto(base+'#survey',wait_until='networkidle')
 page.wait_for_function("""async k=>{const r=await navigator.serviceWorker.getRegistration();return !!r.active&&r.active.state==='activated'&&!r.waiting&&navigator.serviceWorker.controller===r.active&&(await caches.keys()).includes(k)&&!(await caches.keys()).some(x=>x.startsWith('impuls-site:/impuls-site/:')&&x!==k);}""",arg=key_for(target))
 assert page.evaluate(get_data)==saved
 return page
def pdf_must_be_unavailable(ctx,page,phase):
 state['fail_pdf']=True
 try:
  # Test offline transport and reachable server 503 separately.
  observed=page.evaluate(read_pdf)
  assert not observed['ok'],json.dumps({'phase':phase,'transport':'offline','observed':observed,'cache_keys':page.evaluate('caches.keys()')})
  ctx.set_offline(False)
  observed=page.evaluate(read_pdf)
  assert not observed['ok'],json.dumps({'phase':phase,'transport':'http-503','observed':observed})
 finally:
  ctx.set_offline(True)
  state['fail_pdf']=False

def offline_shell(ctx,page,saved):
 ctx.set_offline(True)
 for suffix in ['index.html#survey','?cache-rehearsal=26#survey','#survey']:
  page.goto(base+suffix,wait_until='domcontentloaded')
  assert page.evaluate(get_data)==saved
  assert page.locator('#sec-12 textarea').input_value().startswith('Проверка отката')
try:
 with sync_playwright() as pw:
  for width in [390,1440]:
   state.update(generation='before',fail_shell=False,fail_pdf=False)
   with tempfile.TemporaryDirectory(prefix='impuls-rollback-') as profile:
    ctx=launch(pw,profile,width);page=ctx.pages[0];errors=[]
    ctx.on('page',lambda p:p.on('pageerror',lambda e:errors.append(str(e))))
    page.on('pageerror',lambda e:errors.append(str(e)))
    page.goto(base+'#survey',wait_until='networkidle')
    page.evaluate("navigator.serviceWorker.register('./sw.js')");page.evaluate('navigator.serviceWorker.ready')
    page.wait_for_function('!!navigator.serviceWorker.controller')
    marker='Проверка отката '+str(width)
    page.locator('#sec-12 textarea').fill(marker);page.locator('#sec-12 textarea').blur()
    page.wait_for_function("m=>(localStorage.getItem('impul_survey_draft_v1')||'').includes(m)",arg=marker)
    page.goto(base+'#products',wait_until='networkidle')
    page.locator('#page-products .add-cart-btn').first.click();page.locator('#optQty').fill('2');page.locator('#optNote').fill('Не потерять при откате');page.locator('#optAdd').click();page.locator('#cartToSurvey').click()
    page.wait_for_function("!!document.querySelector('#surveyCartSnapshot').value")
    page.wait_for_function("(localStorage.getItem('impul_survey_draft_v1')||'').includes('Не потерять при откате')")
    saved=page.evaluate(get_data);snapshot=page.locator('#surveyCartSnapshot').input_value()
    # Seed distinguishable obsolete content in the old generation, plus another app.
    page.evaluate("""async k=>{
     await(await caches.open(k)).put(new URL('brochures/impuls_ir25_brochure.pdf',location.href),new Response('%PDF-1.4 deliberately stale fixture'));
     await(await caches.open('neighbour-app')).put('/neighbour-resource',new Response('KEEP'));
    }""",key_for('before'))
    ctx.set_offline(True)
    stale=page.evaluate(read_pdf);assert stale['ok'] and stale['sha']!=hashlib.sha256(PDF).hexdigest()
    ctx.set_offline(False)
    # Reopen the same persistent profile before attempting migration.
    ctx.close();ctx=launch(pw,profile,width);page=ctx.pages[0]
    ctx.on('page',lambda p:p.on('pageerror',lambda e:errors.append(str(e))))
    page.on('pageerror',lambda e:errors.append(str(e)))
    page.goto(base+'#survey',wait_until='networkidle');assert page.evaluate(get_data)==saved
    # Failed installation must leave the previous offline shell usable.
    state.update(generation='after',fail_shell=True)
    assert page.evaluate(update)=='redundant'
    offline_shell(ctx,page,saved);assert page.evaluate(read_pdf)==stale
    ctx.set_offline(False);state['fail_shell']=False
    page=activate(ctx,page,'after',saved)
    assert page.locator('#surveyCartSnapshot').input_value()==snapshot
    offline_shell(ctx,page,saved)
    pdf_must_be_unavailable(ctx,page,'upgrade')
    ctx.set_offline(False)
    actual=page.evaluate(read_pdf);assert actual=={'ok':True,'sha':hashlib.sha256(PDF).hexdigest()};wait_cache(page,key_for('after'))
    ctx.set_offline(True);assert page.evaluate(read_pdf)==actual
    ctx.set_offline(False)
    # Roll back actual shell+worker bytes, but not the user's storage.
    page=activate(ctx,page,'before',saved)
    offline_shell(ctx,page,saved)
    pdf_must_be_unavailable(ctx,page,'rollback')
    ctx.set_offline(False);assert page.evaluate(read_pdf)==actual;wait_cache(page,key_for('before'))
    ctx.set_offline(True);assert page.evaluate(read_pdf)==actual
    keys=page.evaluate('caches.keys()')
    assert key_for('before') in keys and key_for('after') not in keys
    assert page.evaluate("async()=>await(await(await caches.open('neighbour-app')).match('/neighbour-resource')).text()")=='KEEP'
    assert page.evaluate(get_data)==saved
    assert page.locator('#surveyCartSnapshot').input_value()==snapshot
    assert not errors,errors
    report['scenarios'].append({'viewport':[width,844],'persistent_restart':True,'failed_install_preserves_offline':True,'two_tabs_wait_for_activation':True,'activation_observed_outside_scope':True,'pdf_offline_and_http_503_checked_separately':True,'upgrade_rejects_stale_pdf':True,'new_pdf_online_then_offline':True,'rollback_rejects_new_generation_pdf':True,'rollback_pdf_online_then_offline':True,'storage_bytes_preserved':True,'cart_snapshot_preserved':True,'neighbour_cache_preserved':True,'page_errors':errors})
    ctx.close();print('PASS cache upgrade+rollback',width,flush=True)
 report['passed']=True
except Exception as exc:
 report['error']=repr(exc);raise
finally:
 server.shutdown()
 dest=ROOT/'artifacts/stage26/cache-rollback.json';dest.parent.mkdir(parents=True,exist_ok=True);dest.write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
