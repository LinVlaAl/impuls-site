"""A4 multi-page print layout, real Chromium PDF and extracted text."""
from pathlib import Path
from functools import partial
from http.server import ThreadingHTTPServer,SimpleHTTPRequestHandler
from threading import Thread
from playwright.sync_api import sync_playwright
from pypdf import PdfReader
import json
ROOT=Path(__file__).resolve().parents[1]
class Quiet(SimpleHTTPRequestHandler):
 def log_message(self,*a):pass
s=ThreadingHTTPServer(('127.0.0.1',0),partial(Quiet,directory=str(ROOT)))
Thread(target=s.serve_forever,daemon=True).start()
dest=ROOT/'artifacts/content2';dest.mkdir(parents=True,exist_ok=True)
try:
 with sync_playwright() as pw:
  browser=pw.chromium.launch(headless=True,args=['--no-sandbox']);ctx=browser.new_context(accept_downloads=True,service_workers='block');page=ctx.new_page()
  page.goto(f'http://127.0.0.1:{s.server_port}/',wait_until='networkidle')
  items=[{'id':'Тестовая позиция '+str(i),'base':'HA 012','units':2,'kw':12,'volt':380,'series':'IR','opts':['Насос'],'protos':['Modbus'],'note':'Проверка комплектации и переноса строки. '*4} for i in range(1,41)]
  admin={'prices':{x['id']:1000 for x in items},'optPrices':{'Насос':100,'Modbus':0}}
  page.evaluate('(x)=>{localStorage.setItem("impul_site_cart_v1",JSON.stringify(x.items));localStorage.setItem("impul_site_admin_v1",JSON.stringify(x.admin));}',{'items':items,'admin':admin})
  page.reload(wait_until='networkidle');page.locator('#cartBtn').click();page.locator('#cartOffer').click()
  page.locator('#offer-customer').fill('Демонстрационный заказчик — тест, не реальное КП')
  page.locator('#offer-note').fill('КОНЕЦ ПРЕДЛОЖЕНИЯ: проверка последней страницы.')
  with page.expect_download() as di:page.locator('#offerDownload').click()
  path=dest/'demo-offer-40-items.html';di.value.save_as(path)
  page.goto(path.as_uri());page.emulate_media(media='print')
  pdf=dest/'demo-offer-40-items.pdf';page.pdf(path=str(pdf),prefer_css_page_size=True,print_background=True)
  reader=PdfReader(pdf);texts=[x.extract_text() for x in reader.pages];alltext='\n'.join(texts)
  assert len(reader.pages)>1
  for i in range(1,41):assert 'Тестовая позиция '+str(i) in alltext
  assert 'КОНЕЦ ПРЕДЛОЖЕНИЯ' in alltext and '88 000,00' in alltext.replace('\xa0',' ').replace('\u202f',' '),alltext[-2000:]
  # The source Word proposal has this introductory sentence on page one only.
  assert 'следующее оборудование' in texts[0].lower(),texts[0][:1000]
  # The table header, unlike the introductory sentence, must repeat on every page with rows.
  for text in texts:
   if 'Тестовая позиция ' in text:
    assert 'Наименование' in text and 'Количество' in text and 'Цена с НДС' in text,text[:1200]
  for pagepdf in reader.pages:
   assert abs(float(pagepdf.mediabox.width)-595.28)<2
   assert abs(float(pagepdf.mediabox.height)-841.89)<2
  result={'passed':True,'pages':len(reader.pages),'positions':40,'total':88000,'format':'A4','all_positions_present':True,'table_headers_repeated':True,'end_note_present':True}
  (dest/'offer-print.json').write_text(json.dumps(result,ensure_ascii=False,indent=2));print(json.dumps(result,ensure_ascii=False))
  ctx.close();browser.close()
finally:s.shutdown()
