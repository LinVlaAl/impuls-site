"""Current-worker fallback isolation on localhost; no external writes."""
from pathlib import Path
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from threading import Thread
import tempfile,json
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[1]
class Handler(BaseHTTPRequestHandler):
 def log_message(self,*a):pass
 def do_GET(self):
  path=self.path.split('?')[0]
  if path=='/impuls-site/sw.js':body=(ROOT/'sw.js').read_bytes();mime='application/javascript'
  elif path in ['/impuls-site/','/impuls-site/index.html']:body=(ROOT/'index.html').read_bytes();mime='text/html; charset=utf-8'
  else:self.send_error(404);return
  self.send_response(200);self.send_header('Content-Type',mime);self.send_header('Cache-Control','no-store');self.end_headers();self.wfile.write(body)
server=ThreadingHTTPServer(('127.0.0.1',0),Handler);Thread(target=server.serve_forever,daemon=True).start()
base=f'http://127.0.0.1:{server.server_port}/impuls-site/'
report={'production_modified':False,'scenarios':[]}
try:
 with sync_playwright() as pw:
  for width,height in [(390,844),(1440,900)]:
   with tempfile.TemporaryDirectory() as profile:
    ctx=pw.chromium.launch_persistent_context(profile,headless=True,args=['--no-sandbox'],viewport={'width':width,'height':height})
    page=ctx.pages[0];page.goto(base,wait_until='networkidle')
    page.evaluate("navigator.serviceWorker.ready")
    page.wait_for_function("!!navigator.serviceWorker.controller")
    planted=page.evaluate("""async()=>{
     const url=new URL('brochures/isolation-only.pdf',location.href).href;
     const keys=await caches.keys();const current=keys.find(k=>k.includes(':shell-'));
     if(!current)throw Error('Missing current cache');
     for(const key of ['impuls-site:/impuls-site/:20261224-r1','neighbour-app'])
      await(await caches.open(key)).put(url,new Response('%PDF-OLD-ONLY',{headers:{'Content-Type':'application/pdf'}}));
     return {url,current};
    }""")
    ctx.set_offline(True)
    probe=page.evaluate("""async url=>{try{const r=await fetch(url);return {rejected:false,status:r.status,body:await r.text()};}catch(e){return {rejected:true,error:String(e)};}}""",planted['url'])
    assert probe['rejected'],probe
    page.evaluate("""async p=>{await(await caches.open(p.current)).put(p.url,new Response('%PDF-CURRENT'));}""",planted)
    assert page.evaluate("async url=>await(await fetch(url)).text()",planted['url'])=='%PDF-CURRENT'
    assert page.evaluate("""async p=>{for(const k of ['impuls-site:/impuls-site/:20261224-r1','neighbour-app'])if(await(await(await caches.open(k)).match(p.url)).text()!=='%PDF-OLD-ONLY')return false;return true;}""",planted)
    report['scenarios'].append({'width':width,'legacy_and_foreign_fallback_rejected':True,'current_fallback_used':True,'planted_caches_unchanged':True})
    ctx.close()
 report['passed']=True
finally:
 server.shutdown();out=ROOT/'artifacts/cache-isolation/results.json';out.parent.mkdir(parents=True,exist_ok=True);out.write_text(json.dumps(report,ensure_ascii=False,indent=2));print(json.dumps(report,ensure_ascii=False))
