"""Commercial offer: browser/viewport, quote parity, sanitization, print and HTML."""
from pathlib import Path
from functools import partial
from http.server import ThreadingHTTPServer,SimpleHTTPRequestHandler
from threading import Thread
import json, tempfile, os
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[1]
class Quiet(SimpleHTTPRequestHandler):
 def log_message(self,*a):pass
server=ThreadingHTTPServer(('127.0.0.1',0),partial(Quiet,directory=str(ROOT)))
Thread(target=server.serve_forever,daemon=True).start()
base=f'http://127.0.0.1:{server.server_port}/'
items=[{'id':'Импульс Квант-3','base':'PodAir 003 split','units':3,'kw':3.5,'volt':220,'series':'P','opts':['Дренажный насос'],'protos':[],'note':'<img src=x onerror=alert(1)> & "тест"'}, {'id':'Импульс Струна-12','base':'HA 012','units':2,'kw':12,'volt':380,'series':'IR','opts':[],'protos':[],'note':'Без опций'}]
admin={'orgName':'ООО «Тест»','prices':{items[0]['id']:100.01,items[1]['id']:250},'optPrices':{'Дренажный насос':0.02}}
report=[]
try:
 with sync_playwright() as pw:
  for name in ['chromium','firefox','webkit']:
   browser=getattr(pw,name).launch(headless=True,**({'args':['--no-sandbox']} if name=='chromium' else {}))
   for width in [320,390,1440]:
    admin_run=json.loads(json.dumps(admin))
    ctx=browser.new_context(viewport={'width':width,'height':900},accept_downloads=True,reduced_motion='reduce',service_workers='block')
    page=ctx.new_page();errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
    page.goto(base,wait_until='networkidle')
    page.evaluate('(x)=>{localStorage.setItem("impul_site_cart_v1",JSON.stringify(x.items));localStorage.setItem("impul_site_admin_v1",JSON.stringify(x.admin));}',{'items':items,'admin':admin_run})
    page.reload(wait_until='networkidle');saved=page.evaluate('localStorage.getItem("impul_site_cart_v1")')
    diagnostic=page.evaluate('''() => {const a=JSON.parse(localStorage.getItem("impul_site_admin_v1"));const c=JSON.parse(localStorage.getItem("impul_site_cart_v1"));return {optPrices:a.optPrices,selected:c[0].opts,direct:window.impulCartQuote(c,id=>a.prices[id],a.optPrices).rows[0]};}''')
    assert diagnostic['direct']['options']==0.02,diagnostic
    page.locator('#cartBtn').click();page.locator('#cartOffer').click()
    page.locator('#offer-customer').fill('<script>window.pwned=1</script> «Заказчик»')
    page.locator('#offer-project').fill('Серверная А')
    page.locator('#offer-discount').fill('10')
    text=page.locator('#offerPreview').inner_text()
    assert page.locator('#offerPreview .offer-brand img[alt="Логотип System Technik"]').count()==1
    assert page.locator('#offerPreview .offer-brand img').get_attribute('src').startswith('data:image/webp;base64,')
    assert page.locator('#offerPreview .offer-brand img').evaluate('(img)=>img.complete && img.naturalWidth > 0'), 'embedded logo did not decode'
    assert 'ООО «ТЕСТ»' in text.upper(),text[:1200]
    assert 'SYSTEM TECHNIK' not in text and 'pure energy' not in text,text[:1200]
    assert '125239' in text and 'info@sstmk.ru' in text and '044525700' in text,text[:1600]
    assert '720,09' in text,text
    assert '80,00' in text,text
    assert page.locator('#offerPreview script').count()==0
    assert page.locator('#offerPreview img').count()==1
    assert not page.evaluate('window.pwned')
    overflow=page.locator('#offerPreview').evaluate("""e=>({client:e.clientWidth,scroll:e.scrollWidth,rect:e.getBoundingClientRect().toJSON(),offenders:[...e.querySelectorAll('*')].map(x=>({tag:x.tagName,cls:typeof x.className==='string'?x.className:'',id:x.id,scroll:x.scrollWidth,client:x.clientWidth,rect:x.getBoundingClientRect().toJSON(),text:(x.innerText||'').slice(0,100)})).filter(x=>x.rect.right>e.getBoundingClientRect().right+1||x.rect.left<e.getBoundingClientRect().left-1).slice(0,12)})""")
    assert overflow['scroll']-overflow['client']<=1, {'browser':name,'width':width,'overflow':overflow}
    assert page.evaluate('document.documentElement.scrollWidth-innerWidth')<=1
    page.locator('#offer-discount').fill('100');assert not page.locator('#offerDownload').is_disabled();assert '0,00' in page.locator('#offerPreview .offer-total-row strong').inner_text()
    page.locator('#offer-discount').fill('-1');assert page.locator('#offerDownload').is_disabled()
    page.locator('#offer-discount').fill('101');assert page.locator('#offerDownload').is_disabled()
    page.locator('#offer-discount').fill('');assert page.locator('#offerPrint').is_disabled()
    page.locator('#offer-discount').fill('10')
    with page.expect_download() as di:page.locator('#offerDownload').click()
    with tempfile.TemporaryDirectory() as td:
     p=Path(td)/'offer.html';di.value.save_as(p);html=p.read_text()
     assert '&lt;script&gt;' in html and '<script>' not in html
     assert '720,09' in html and '@page{size:A4' in html
     assert 'src="http' not in html and 'href="http' not in html
    # Print action calls iframe-local print without popup.
    page.evaluate("window.__prints=0;const original=document.createElement.bind(document);document.createElement=function(...args){const el=original(...args);if(args[0]==='iframe')el.addEventListener('load',()=>{el.contentWindow.print=()=>window.__prints++;});return el;};")
    page.locator('#offerPrint').click();page.wait_for_function('window.__prints===1')
    assert '720,09' in page.frame_locator('#offerPrintFrame').locator('body').inner_text()
    page.locator('#offerClose').click();assert page.locator('#offerOverlay').count()==0
    assert page.evaluate('localStorage.getItem("impul_site_cart_v1")')==saved
    # A selected option without an explicit price must make the quote incomplete.
    page.evaluate('(a)=>{delete a.optPrices["Дренажный насос"];localStorage.setItem("impul_site_admin_v1",JSON.stringify(a));}',admin_run)
    page.reload(wait_until='networkidle');page.locator('#cartBtn').click();page.locator('#cartOffer').click()
    option_text=page.locator('#offerPreview').inner_text().lower()
    assert 'неполная' in option_text and 'некорректная цена опции' in option_text,option_text
    assert 'не рассчитано' in option_text,option_text
    # An explicitly configured zero price is valid and remains complete.
    admin_run['optPrices']['Дренажный насос']=0
    page.evaluate('(a)=>localStorage.setItem("impul_site_admin_v1",JSON.stringify(a))',admin_run)
    page.reload(wait_until='networkidle');page.locator('#cartBtn').click();page.locator('#cartOffer').click()
    assert 'Итог с НДС' in page.locator('#offerPreview').inner_text()
    assert 'неполная' not in page.locator('#offerPreview').inner_text().lower()
    page.locator('#offerClose').click();page.locator('#cartClose').click()
    # Missing base price must not appear as a complete offer.
    page.evaluate('(a)=>{delete a.prices[Object.keys(a.prices)[1]];localStorage.setItem("impul_site_admin_v1",JSON.stringify(a));}',admin)
    page.reload(wait_until='networkidle');page.locator('#cartBtn').click();page.locator('#cartOffer').click()
    assert 'полная стоимость' in page.locator('#offerPreview').inner_text().lower()
    assert 'неполная' in page.locator('#offerPreview').inner_text()
    page.locator('#offer-number').press('Escape');assert page.locator('#offerOverlay').count()==0
    assert not errors,errors
    report.append({'browser':name,'width':width,'passed':True,'overflow_px':0,'script_injection':False,'print_frame':True,'cart_unchanged':True})
    ctx.close();print('PASS offer',name,width,flush=True)
   browser.close()
finally:
 server.shutdown()
 dest=ROOT/'artifacts/content2';dest.mkdir(parents=True,exist_ok=True)
 (dest/'offer-browser.json').write_text(json.dumps(report,ensure_ascii=False,indent=2))
