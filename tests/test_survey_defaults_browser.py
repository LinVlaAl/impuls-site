"""Clear must use HTML defaults even if browser restored fields before init."""
from pathlib import Path
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread
import os
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[1]
html=(ROOT/'index.html').read_text()
pos=html.index('/* Опросный лист: локальный черновик, не отправка заявки. */')
html=html[:pos]+"""document.querySelector('#sec-12 textarea').value='RESTORED PRIVATE TEXT';
document.querySelector('#sec-1 input[type=email]').value='restored@example.com';
"""+html[pos:]
class Handler(BaseHTTPRequestHandler):
 def log_message(self,*a):pass
 def do_GET(self):
  if self.path.split('?')[0] != '/':self.send_error(404);return
  self.send_response(200);self.send_header('Content-Type','text/html; charset=utf-8');self.end_headers();self.wfile.write(html.encode())
server=ThreadingHTTPServer(('127.0.0.1',0),Handler)
Thread(target=server.serve_forever,daemon=True).start()
try:
 with sync_playwright() as pw:
  name=os.environ.get('BROWSER','chromium')
  browser=getattr(pw,name).launch(headless=True,**({'args':['--no-sandbox']} if name=='chromium' else {}))
  page=browser.new_page();page.goto(f'http://127.0.0.1:{server.server_port}/#survey')
  assert page.locator('#sec-12 textarea').input_value()=='RESTORED PRIVATE TEXT'
  page.locator('#sec-12 textarea').fill('NEW PRIVATE TEXT')
  assert page.evaluate("!!localStorage.getItem('impul_survey_draft_v1')")
  page.once('dialog',lambda d:d.accept());page.locator('#surveyDraftClear').click()
  page.wait_for_function("document.querySelector('#sec-12 textarea').value === ''")
  assert page.locator('#sec-1 input[type=email]').input_value()==''
  assert page.evaluate("localStorage.getItem('impul_survey_draft_v1')") is None
  assert page.evaluate("""()=>[...document.querySelectorAll('#page-survey .section input,#page-survey .section textarea')].filter(e=>!e.closest('#submit-section')).every(e=>e.type==='checkbox'||e.type==='radio'?e.checked===e.defaultChecked:e.value===e.defaultValue)""")
  print('PASS',name,'clear discards pre-init restored private data and returns markup defaults')
  browser.close()
finally:
 server.shutdown();server.server_close()
