"""Survey transfer preserves per-position configurations and handwritten fields."""
from pathlib import Path
from functools import partial
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from threading import Thread
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[1]
class Quiet(SimpleHTTPRequestHandler):
    def log_message(self,*a): pass
server=ThreadingHTTPServer(('127.0.0.1',0),partial(Quiet,directory=str(ROOT)))
Thread(target=server.serve_forever,daemon=True).start()
try:
  with sync_playwright() as pw:
    browser=pw.chromium.launch(headless=True,args=['--no-sandbox'])
    for width,height in [(320,568),(390,844),(1440,900)]:
      ctx=browser.new_context(viewport={'width':width,'height':height},accept_downloads=True,reduced_motion='reduce')
      page=ctx.new_page();errors=[];page.on('pageerror',lambda e: errors.append(str(e)))
      page.goto(f'http://127.0.0.1:{server.server_port}/#survey');page.wait_for_load_state('networkidle')
      page.locator('#sendBtn').click();assert 'Лист пуст' in page.locator('#sendStatus').inner_text()
      page.locator('#sec-12 textarea').fill('Комментарий заказчика: не менять')
      page.locator('#sec-6 .checks input[type=checkbox]').first.check()
      page.locator('#sendBtn').click();assert 'e-mail или телефон' in page.locator('#sendStatus').inner_text()
      page.locator('#sec-1 input[type=email]').fill('invalid')
      page.locator('#sendBtn').click();assert 'Проверьте e-mail' in page.locator('#sendStatus').inner_text()
      page.locator('#sec-1 input[type=email]').fill('')
      page.locator('#sec-1 input[type=tel]').fill('abc')
      page.locator('#sendBtn').click();assert 'Проверьте телефон' in page.locator('#sendStatus').inner_text()
      page.locator('#sec-1 input[type=tel]').fill('+7 (495) 123-45-67')
      page.locator('a.nav-link[href="#products"]').click()
      for idx,qty,option,proto,note in [(0,'2',0,1,'Комплект А; отдельный RAL'),(4,'1',1,0,'Комплект Б; другой протокол')]:
        page.locator('#page-products .add-cart-btn').nth(idx).click()
        page.locator('#optQty').fill(qty);page.locator('.opt-opt').nth(option).check();page.locator('.opt-proto').nth(proto).check();page.locator('#optNote').fill(note)
        page.locator('#optAdd').click();page.locator('#cartClose').click()
      page.locator('#cartBtn').click();page.locator('#cartToSurvey').click()
      page.wait_for_function("location.hash === '#survey'")
      snap=page.locator('#surveyCartSnapshot').input_value()
      assert 'Комплект А; отдельный RAL' in snap and 'Комплект Б; другой протокол' in snap,snap
      assert 'RS485 / Modbus RTU' in snap and 'CAN (серия Струна)' in snap,snap
      assert page.locator('#sec-6 > .grid > .field').nth(2).locator('input').input_value()=='3'
      assert page.locator('#sec-6 > .grid > .field').first.locator('select').evaluate('(e)=>e.selectedIndex')==4
      assert page.locator('#sec-12 textarea').input_value()=='Комментарий заказчика: не менять'
      assert page.locator('#sec-6 .checks input[type=checkbox]').first.is_checked()
      page.locator('#cartBtn').click();page.locator('#cartToSurvey').click()
      assert page.locator('#surveyCartSnapshot').input_value()==snap
      assert page.locator('#sec-12 textarea').input_value()=='Комментарий заказчика: не менять'
      with page.expect_download() as info:page.locator('#sendBtn').click()
      txt=Path(info.value.path()).read_text(encoding='utf-8-sig')
      assert 'Комплектация по позициям (снимок корзины)' in txt and snap in txt
      assert txt.count('Комплект А; отдельный RAL')==1 and 'Комментарий заказчика' in txt
      assert page.evaluate('document.documentElement.scrollWidth <= document.documentElement.clientWidth+1')
      assert not errors,errors
      print(f'PASS {width}: empty/contact validation; mixed-series transfer; per-item options/protocols/notes; total quantity; repeat replaces snapshot; manual fields preserved; downloaded TXT; layout; no JS errors')
      ctx.close()
    browser.close()
finally:server.shutdown()
