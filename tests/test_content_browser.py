from pathlib import Path
from http.server import ThreadingHTTPServer,SimpleHTTPRequestHandler
from threading import Thread
from functools import partial
import json
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[1]
class Handler(SimpleHTTPRequestHandler):
 def log_message(self,*a):pass
server=ThreadingHTTPServer(('127.0.0.1',0),partial(Handler,directory=str(ROOT)))
Thread(target=server.serve_forever,daemon=True).start()
base='http://127.0.0.1:'+str(server.server_port)+'/'
results=[]
try:
 with sync_playwright() as pw:
  for browser in ['chromium','firefox','webkit']:
   engine=getattr(pw,browser).launch(headless=True)
   for width in [320,390,1440]:
    ctx=engine.new_context(viewport={'width':width,'height':844},accept_downloads=True);page=ctx.new_page();errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
    page.goto(base+'#downloads',wait_until='networkidle')
    assert page.locator('.doc-model:visible').count()==29
    page.locator('#docSeries').select_option('Квант');assert page.locator('.doc-model:visible').count()==4
    page.locator('#docSeries').select_option('');page.locator('#docSearch').fill('Струна-12');assert page.locator('.doc-model:visible').count()==1
    href=page.locator('.doc-model:visible .doc-link').first.get_attribute('href')
    response=ctx.request.get(base+href);assert response.status==200 and response.body().startswith(b'%PDF-')
    if browser=='chromium':
     with page.expect_download() as ev:page.locator('.doc-model:visible .doc-link').first.click()
     assert ev.value.failure() is None
    page.locator('#docSearch').fill('неизвестная модель');assert page.locator('.doc-model:visible').count()==0
    assert 'не найдены' in page.locator('#docResults').inner_text()
    page.locator('#docSearch').fill('')
    for route in ['home','products','usecases','select','eng','training','survey','norms','downloads','journal','contacts']:
     page.locator('.main-nav .nav-link[href="#'+route+'"]').click()
     page.wait_for_url("**/#"+route)
     page.wait_for_function("route => Array.from(document.querySelectorAll('.site-page')).every(p => p.hidden === (p.id !== 'page-' + route))", arg=route)
     if route=='products':assert page.locator('#brochures .card').count()==4
     assert page.locator('#quiz-001').count()==1
     quiz_state=page.locator('#quiz-001').evaluate("el => ({visible: !!(el.offsetWidth || el.offsetHeight || el.getClientRects().length), parent: el.parentElement && el.parentElement.id, page: el.closest('.site-page') && el.closest('.site-page').id, pageHidden: el.closest('.site-page') && el.closest('.site-page').hidden, display: getComputedStyle(el).display, bodyMarker: document.documentElement.getAttribute('data-quiz-parent-check')})")
     assert quiz_state['page'] == 'page-training', (route, quiz_state, errors)
     assert page.locator('#quiz-001').is_visible() == (route == 'training'), (route, quiz_state, page.locator('#page-training').get_attribute('hidden'))
     if route=='journal':
      assert page.locator('.journal-article').count()==3
      page.locator('[data-journal-target]').last.click()
      page.wait_for_function("document.activeElement.tagName==='H2'")
     # Check new content locally; legacy header overflow is reported separately.
     selector={'downloads':'#page-downloads','products':'#brochures','journal':'#page-journal'}.get(route)
     if selector:
      overflow=page.locator(selector).evaluate('(el)=>({scroll:el.scrollWidth,client:el.clientWidth,body:document.documentElement.scrollWidth,viewport:innerWidth})')
      assert overflow['scroll']<=overflow['client']+1,(route,width,overflow)
      results.append({'browser':browser,'width':width,'route':route,'content_no_overflow':True,'page_overflow_px':max(0,overflow['body']-overflow['viewport'])})
     else:
      results.append({'browser':browser,'width':width,'route':route,'quiz_visible':route=='training'})
    assert not errors,errors
    ctx.close()
   engine.close()
 print(json.dumps(results,ensure_ascii=False,indent=2))
finally:server.shutdown()
