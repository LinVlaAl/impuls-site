/* Commercial offer: same quote model as basket; no network or new stored contact data. */
  function offerOpen() {
    if (!cart.length) return;
    var quote = cartQuote();
    var wrap = document.createElement('div'); wrap.id = 'offerOverlay'; wrap.className = 'offer-overlay';
    wrap.setAttribute('role','dialog'); wrap.setAttribute('aria-modal','true'); wrap.setAttribute('aria-labelledby','offerTitle');
    var fields = [['number','Номер КП',''],['customer','Заказчик',''],['project','Объект / проект',''],['manager','Ответственный и контакты',''],['valid','Срок действия','По согласованию'],['delivery','Срок и место поставки','По согласованию'],['payment','Условия оплаты','По согласованию'],['vat','Условия НДС','Требуют согласования']];
    wrap.innerHTML = '<div class="offer-panel"><div class="offer-actions"><h2 id="offerTitle">Коммерческое предложение</h2><button id="offerClose" type="button">Закрыть</button></div><p>Предварительное КП из текущей корзины. Реквизиты не сохраняются после закрытия. Цены опций без значения считаются без доплаты — подтвердите комплектацию перед отправкой.</p><div class="offer-fields">' + fields.map(function(f){return '<label>'+f[1]+'<input id="offer-'+f[0]+'" maxlength="300" value="'+escPdf(f[2])+'"></label>';}).join('') + '<label>Скидка, %<input id="offer-discount" type="number" min="0" max="100" step="0.01" value="0"></label><label>Примечание<textarea id="offer-note" maxlength="4000"></textarea></label></div><p id="offerStatus" role="status" aria-live="polite"></p><div class="offer-actions"><button id="offerPrint" type="button">Печать / сохранить PDF</button><button id="offerDownload" type="button">Скачать HTML КП</button></div><div id="offerPreview"></div></div>';
    cartOverlay.classList.remove('open');document.body.appendChild(wrap);document.body.classList.add('impul-offer-open');
    var focusBefore=document.activeElement;
    function close(){var frame=document.getElementById('offerPrintFrame');if(frame)frame.remove();wrap.remove();document.body.classList.remove('impul-offer-open');cartOverlay.classList.add('open');if(focusBefore&&focusBefore.isConnected)focusBefore.focus();}
    wrap.querySelector('#offerClose').onclick=close;
    wrap.addEventListener('keydown',function(e){
      if(e.key==='Escape'){e.preventDefault();e.stopPropagation();close();}
      if(e.key==='Tab'){
        var all=Array.from(wrap.querySelectorAll('button,input,textarea')).filter(function(x){return !x.disabled;});
        var first=all[0],last=all[all.length-1];
        if(e.shiftKey&&document.activeElement===first){e.preventDefault();last.focus();}
        else if(!e.shiftKey&&document.activeElement===last){e.preventDefault();first.focus();}
      }
    });
    function field(k){return wrap.querySelector('#offer-'+k).value.trim();}
    function model(){
      var raw=field('discount'),discount=Number(raw);
      if(raw===''||!isFinite(discount)||discount<0||discount>100){return null;}
      function cents(n){var v=Math.round((n+Number.EPSILON)*100);return Number.isSafeInteger(v)?v:null;}
      var gross=0,net=0,invalid=false;
      var rows=quote.rows.map(function(q,i){
        var unit=q.complete?cents(q.unit):null;
        var unitNet=unit===null?null:Math.round(unit*(100-discount)/100);
        var sum=unit===null?null:unit*q.qty,final=unitNet===null?null:unitNet*q.qty;
        if(sum!==null&&(!Number.isSafeInteger(sum)||!Number.isSafeInteger(final)||!Number.isSafeInteger(gross+sum)||!Number.isSafeInteger(net+final))){invalid=true;}
        if(sum!==null){gross+=sum;net+=final;}
        if(q.complete&&unit===null)invalid=true;
        return {item:cart[i],quote:q,unit:unit,unitNet:unitNet,sum:final};
      });
      return invalid?null:{rows:rows,gross:gross,net:net,saved:gross-net,discount:discount,incomplete:quote.incomplete};
    }
    function money(c){return c===null?'Не рассчитано':cartMoney(c/100);}
    function article(m){
      var org=ADMIN.state.orgName||'ООО «Системотехника»';
      return '<article class="offer-document"><header><div class="offer-brand">ИМПУЛЬС</div><div>'+escPdf(org)+'</div><h1>Коммерческое предложение'+(field('number')?' № '+escPdf(field('number')):'')+'</h1><p>от '+new Date().toLocaleDateString('ru-RU')+'</p></header><dl>'+[['Заказчик',field('customer')],['Объект',field('project')],['Ответственный',field('manager')]].map(function(f){return '<dt>'+f[0]+'</dt><dd>'+escPdf(f[1]||'Не указан')+'</dd>';}).join('')+'</dl><p>Предварительное предложение. Окончательная комплектация и условия подтверждаются поставщиком.</p>'+(m.incomplete?'<p class="offer-warning">Не все цены определены. Полная стоимость предложения не рассчитана; ниже указана только сумма позиций с известной ценой.</p>':'')+'<table class="offer-table"><thead><tr><th>№ / оборудование и комплектация</th><th>Кол-во</th><th>Цена за шт. после скидки</th><th>Сумма</th></tr></thead><tbody>'+m.rows.map(function(row,i){var it=row.item;return '<tr><td><strong>'+(i+1)+'. '+escPdf(it.id)+'</strong><div>База '+escPdf(it.base)+' · '+escPdf(String(it.kw))+' кВт · '+escPdf(String(it.volt))+' В</div><div>'+escPdf(optText(it))+'</div><small>'+escPdf(row.quote.status)+'; до скидки: '+money(row.unit)+'</small></td><td>'+escPdf(String(row.quote.qty))+'</td><td>'+money(row.unitNet)+'</td><td>'+money(row.sum)+'</td></tr>';}).join('')+'</tbody></table><section class="offer-totals"><p>Скидка: '+m.discount.toLocaleString('ru-RU')+'% ('+money(m.saved)+')</p><p><strong>'+(m.incomplete?'Сумма известных позиций (неполная)':'Итого')+': '+money(m.net)+'</strong></p><p>Округление цены единицы после скидки до копеек; затем умножение на количество.</p></section><h2>Условия предложения</h2><dl>'+[['НДС',field('vat')],['Оплата',field('payment')],['Поставка',field('delivery')],['Срок действия',field('valid')]].map(function(f){return '<dt>'+f[0]+'</dt><dd>'+escPdf(f[1]||'По согласованию')+'</dd>';}).join('')+'</dl><p>Монтаж и пусконаладка не включены, если отдельно не согласовано. Это предварительный расчёт, а не подтверждение заказа.</p>'+(field('note')?'<h2>Примечание</h2><p class="offer-note">'+escPdf(field('note'))+'</p>':'')+'<footer>ТМ «Импульс» · lva@sstmk.ru · +7 (495) 255-03-39</footer></article>';
    }
    var style = 'body{margin:0;color:#182438;background:#fff;font:14px Arial,sans-serif}.offer-document{max-width:980px;margin:auto;padding:28px;overflow-wrap:anywhere}.offer-brand{font-size:28px;font-weight:bold;letter-spacing:3px;color:#213e68}h1{font-size:25px}h2{font-size:18px}dl{display:grid;grid-template-columns:150px minmax(0,1fr);gap:8px}dt{font-weight:bold}dd{margin:0;white-space:pre-wrap}table{border-collapse:collapse;width:100%;table-layout:fixed}th,td{border:1px solid #b5c1ce;padding:9px;text-align:left;vertical-align:top}th:first-child{width:48%}thead{display:table-header-group}tr{break-inside:avoid}.offer-warning{border:2px solid #b66814;padding:12px}.offer-totals{break-inside:avoid;text-align:right}.offer-note{white-space:pre-wrap}footer{margin-top:24px;padding-top:12px;border-top:1px solid #bbb;font-size:12px}@page{size:A4;margin:14mm}@media print{body{font-size:10pt}.offer-document{max-width:none;padding:0}th,td{padding:6px}header{break-inside:avoid}}@media screen and (max-width:600px){.offer-document{padding:12px;font-size:12px}th,td{padding:4px}dl{grid-template-columns:100px minmax(0,1fr)}h1{font-size:20px}}';
    function html(m){return '<!doctype html><html lang="ru"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>КП Импульс</title><style>'+style+'</style></head><body>'+article(m)+'</body></html>';}
    function refresh(){var m=model();wrap.querySelector('#offerStatus').textContent=m?(m.incomplete?'Внимание: стоимость неполная.':'Расчёт готов. НДС указан текстом и автоматически не начисляется.'):'Проверьте скидку (0–100%) и допустимый диапазон сумм.';wrap.querySelector('#offerPrint').disabled=!m;wrap.querySelector('#offerDownload').disabled=!m;wrap.querySelector('#offerPreview').innerHTML=m?'<style>'+'#offerPreview .offer-document{padding:12px;overflow-wrap:anywhere}#offerPreview .offer-brand{font-size:26px;font-weight:bold}#offerPreview dl{display:grid;grid-template-columns:100px minmax(0,1fr);gap:8px}#offerPreview dd{margin:0;white-space:pre-wrap}#offerPreview table{border-collapse:collapse;table-layout:fixed;width:100%;min-width:0!important}#offerPreview th,#offerPreview td{min-width:0!important;white-space:normal!important;overflow-wrap:anywhere;word-break:break-word}#offerPreview .offer-document{min-width:0;width:100%;box-sizing:border-box}#offerPreview{min-width:0;max-width:100%;font-size:12px}#offerPreview th,#offerPreview td{border:1px solid #bbc6d0;padding:5px;text-align:left;vertical-align:top}#offerPreview th:first-child{width:46%}#offerPreview .offer-warning{border:2px solid #b66814;padding:10px}#offerPreview .offer-note{white-space:pre-wrap}'+'</style>'+article(m):'';return m;}
    wrap.querySelector('.offer-fields').addEventListener('input',refresh);
    wrap.querySelector('#offerDownload').onclick=function(){var m=refresh();if(!m)return;var u=URL.createObjectURL(new Blob([html(m)],{type:'text/html;charset=utf-8'}));var a=document.createElement('a');a.href=u;a.download='КП Импульс.html';a.click();setTimeout(function(){URL.revokeObjectURL(u);},1000);};
    wrap.querySelector('#offerPrint').onclick=function(){var m=refresh();if(!m)return;var old=document.getElementById('offerPrintFrame');if(old)old.remove();var f=document.createElement('iframe');f.id='offerPrintFrame';f.title='Печать коммерческого предложения';f.style.cssText='position:fixed;left:-10000px;top:0;width:800px;height:1100px;border:0';f.onload=function(){f.contentWindow.focus();f.contentWindow.print();};f.srcdoc=html(m);document.body.appendChild(f);};
    refresh();wrap.querySelector('#offer-number').focus();
  }
