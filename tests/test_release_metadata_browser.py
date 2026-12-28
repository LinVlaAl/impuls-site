from pathlib import Path
from functools import partial
from http.server import ThreadingHTTPServer,SimpleHTTPRequestHandler
import json,threading,subprocess,sys
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[1]
# Test the current build, never a leftover _site from a prior release.
subprocess.run([sys.executable,'build.py'],cwd=ROOT,check=True,stdout=subprocess.PIPE)
subprocess.run([sys.executable,'scripts/prepare_pages.py'],cwd=ROOT,check=True,stdout=subprocess.PIPE)
history_count=len(json.loads((ROOT/'release-info.json').read_text())['history'])
class Quiet(SimpleHTTPRequestHandler):
 def log_message(self,*a):pass
server=ThreadingHTTPServer(('127.0.0.1',0),partial(Quiet,directory=str(ROOT/'_site')))
threading.Thread(target=server.serve_forever,daemon=True).start()
base='http://127.0.0.1:'+str(server.server_port)+'/'
version=json.loads((ROOT/'release-info.json').read_text())['version'];report=[]
try:
 with sync_playwright() as pw:
  for name in ['chromium','firefox','webkit']:
   browser=getattr(pw,name).launch();ctx=browser.new_context(service_workers='allow');page=ctx.new_page();errors=[]
   page.on('pageerror',lambda e:errors.append(str(e)))
   page.goto(base,wait_until='networkidle');page.wait_for_function('navigator.serviceWorker.controller !== null')
   for width in [320,390,1440]:
    page.set_viewport_size({'width':width,'height':844})
    footer=page.locator('#impReleaseInfo');footer.scroll_into_view_if_needed();footer.locator('details').evaluate('(el)=>el.open=true')
    assert footer.locator('#impReleaseVersion').inner_text()==version
    assert footer.get_attribute('data-build-id') and footer.locator('ol > li').count()==history_count
    box=footer.bounding_box();assert box['x']>=-1 and box['x']+box['width']<=width+1,box
    assert page.evaluate('document.documentElement.scrollWidth <= innerWidth+1')
   page.evaluate("document.body.classList.add('dark')")
   assert page.locator('#impReleaseInfo').is_visible()
   ctx.set_offline(True);page.reload(wait_until='domcontentloaded')
   assert page.locator('#impReleaseVersion').inner_text()==version
   assert ctx.request.get(base+'release-info.json').status==404
   assert not errors,errors
   report.append({'browser':name,'widths':[320,390,1440],'history':True,'offline':True,'no_page_errors':True})
   ctx.close();browser.close()
finally:server.shutdown()
out=ROOT/'artifacts/stage23/version-browser.json';out.parent.mkdir(parents=True,exist_ok=True);out.write_text(json.dumps(report,indent=2));print(json.dumps(report))
