"""Deterministic navigation while a real worker is activating; loopback only.
Test-only activation barrier delays completion, not the production cache logic.
"""
import asyncio, hashlib, json, threading
from pathlib import Path
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlsplit
from playwright.async_api import async_playwright
ROOT=Path(__file__).resolve().parents[1]
OLD=ROOT/'tests/fixtures/stage25-cache-rollback'
versions={g:{n:(p/n).read_bytes() for n in ['index.html','sw.js']} for g,p in [('before',OLD),('after',ROOT)]}
state={'generation':'before'}
release=threading.Event();release.set()
entered=threading.Event()
barrier=b"\nself.addEventListener('activate', e => e.waitUntil(fetch(new URL('../activation-gate', self.registration.scope)).then(r=>{if(!r.ok)throw Error('gate');})));\n"
class Handler(BaseHTTPRequestHandler):
 def log_message(self,*a):pass
 def do_GET(self):
  path=urlsplit(self.path).path
  if path=='/activation-gate':
   entered.set()
   if not release.wait(20):self.send_error(504);return
   data,mime=b'OK','text/plain'
  elif path=='/observer':data,mime=b'<!doctype html><title>Observer</title>','text/html'
  elif path=='/impuls-site/sw.js':data,mime=versions[state['generation']]['sw.js']+barrier,'application/javascript'
  elif path in ['/impuls-site/','/impuls-site/index.html']:data,mime=versions[state['generation']]['index.html'],'text/html; charset=utf-8'
  else:self.send_error(404);return
  self.send_response(200);self.send_header('Content-Type',mime);self.send_header('Cache-Control','no-store');self.send_header('Content-Length',str(len(data)));self.end_headers()
  try:self.wfile.write(data)
  except (BrokenPipeError,ConnectionResetError):pass
server=ThreadingHTTPServer(('127.0.0.1',0),Handler)
threading.Thread(target=server.serve_forever,daemon=True).start()
origin=f'http://127.0.0.1:{server.server_port}'
base=origin+'/impuls-site/'
prefix='impuls-site:/impuls-site/:'
key=lambda g:prefix+'shell-'+hashlib.sha256(versions[g]['index.html']).hexdigest()[:24]
get_data="Object.fromEntries(['impul_survey_draft_v1','impul_site_cart_v1'].map(k=>[k,localStorage.getItem(k)]))"
report={'schema':1,'passed':False,'github_modified':False,'production_modified':False,'test_only_activation_barrier':True,'production_service_worker_logic_changed':False,'scenarios':[]}
async def main():
 async with async_playwright() as pw:
  browser=await pw.chromium.launch(headless=True,args=['--no-sandbox'])
  try:
   for width in [320,390,1440]:
    state['generation']='before';release.set();entered.clear()
    ctx=await browser.new_context(viewport={'width':width,'height':844},reduced_motion='reduce')
    errors=[]
    ctx.on('page',lambda p:p.on('pageerror',lambda e:errors.append(str(e))))
    page=await ctx.new_page();await page.goto(base+'#survey',wait_until='networkidle')
    await page.evaluate("navigator.serviceWorker.register('./sw.js')")
    await page.evaluate('navigator.serviceWorker.ready')
    await page.wait_for_function('!!navigator.serviceWorker.controller')
    await page.locator('#sec-12 textarea').fill('Навигация при активации '+str(width))
    await page.locator('#sec-12 textarea').blur()
    await page.goto(base+'#products',wait_until='networkidle')
    await page.locator('#page-products .add-cart-btn').first.click()
    await page.locator('#optQty').fill('2');await page.locator('#optNote').fill('Сохранить при смене версии')
    await page.locator('#optAdd').click();await page.locator('#cartToSurvey').click()
    await page.wait_for_function("(localStorage.getItem('impul_survey_draft_v1')||'').includes('Сохранить при смене версии')")
    saved=await page.evaluate(get_data)
    snapshot=await page.locator('#surveyCartSnapshot').input_value()
    await page.evaluate("async()=>{const c=await caches.open('neighbour-app');await c.put('/neighbour-resource',new Response('KEEP'));}")
    for target in ['after','before']:
     state['generation']=target
     await page.evaluate("async()=>{const r=await navigator.serviceWorker.getRegistration();await r.update();}")
     await page.wait_for_function('async()=>!!(await navigator.serviceWorker.getRegistration()).waiting')
     entered.clear();release.clear()
     # Leave the old controlled document, but DO NOT wait for activation before returning.
     await page.goto(origin+'/observer',wait_until='domcontentloaded')
     assert await asyncio.to_thread(entered.wait,10),'Activation barrier not entered'
     status=await page.evaluate("async b=>{const r=await navigator.serviceWorker.getRegistration(b);return r.active.state;}",base)
     assert status=='activating',status
     requested=asyncio.get_running_loop().create_future()
     def on_request(req):
      if req.is_navigation_request() and req.url.startswith(base) and not requested.done():requested.set_result(req.url)
     page.on('request',on_request)
     navigation=asyncio.create_task(page.goto(base+'?activation-race=1#survey',wait_until='networkidle'))
     await asyncio.wait_for(requested,10)
     release.set()
     response=await asyncio.wait_for(navigation,20)
     page.remove_listener('request',on_request)
     assert response.status==200
     await page.wait_for_function("async k=>{const r=await navigator.serviceWorker.getRegistration();return r.active.state==='activated'&&!r.waiting&&!!navigator.serviceWorker.controller&&(await caches.keys()).includes(k)&&!(await caches.keys()).some(x=>x.startsWith('impuls-site:/impuls-site/:')&&x!==k);}",arg=key(target))
     assert await page.evaluate(get_data)==saved
     assert await page.locator('#surveyCartSnapshot').input_value()==snapshot
     await ctx.set_offline(True)
     for suffix in ['index.html#survey','?offline-race=1#survey']:
      resp=await page.goto(base+suffix,wait_until='domcontentloaded');assert resp.status==200
      assert hashlib.sha256((await resp.body())).hexdigest()==hashlib.sha256(versions[target]['index.html']).hexdigest()
      assert await page.evaluate(get_data)==saved
     await ctx.set_offline(False)
     assert await page.evaluate("async()=>await(await(await caches.open('neighbour-app')).match('/neighbour-resource')).text()")=='KEEP'
     report['scenarios'].append({'width':width,'transition':target,'navigation_requested_while_activating':True,'offline_shell_exact_generation':True,'cart_draft_snapshot_preserved':True,'foreign_cache_preserved':True})
     print('PASS activation navigation',width,target,flush=True)
    assert not errors,errors
    await ctx.close()
   report['passed']=True
  finally:release.set();await browser.close()
try:asyncio.run(main())
finally:
 release.set();server.shutdown()
 out=ROOT/'artifacts/navigation-activation/results.json';out.parent.mkdir(parents=True,exist_ok=True)
 out.write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
