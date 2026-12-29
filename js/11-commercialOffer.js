/* Commercial offer: template aligned with the supplied System Technik proposal. */
  function offerOpen() {
    if (!cart.length) return;
    var quote = cartQuote();
    var wrap = document.createElement('div');
    wrap.id = 'offerOverlay'; wrap.className = 'offer-overlay';
    wrap.setAttribute('role','dialog'); wrap.setAttribute('aria-modal','true'); wrap.setAttribute('aria-labelledby','offerTitle');
    var fields = [
      ['number','Номер КП',''],['customer','В компанию',''],['recipient','Кому',''],['project','Место поставки',''],
      ['valid','Срок действия','3 календарных дня'],
      ['delivery','Срок и место поставки','60–80 календарных дней; доставка до склада покупателя'],
      ['payment','Условия оплаты','Аванс 35%'],
      ['vat','НДС','22% включён в цену'],
      ['signRole','Должность',''],['signName','ФИО','']
    ];
    wrap.innerHTML = '<div class="offer-panel"><div class="offer-actions"><h2 id="offerTitle">Коммерческое предложение</h2><button id="offerClose" type="button">Закрыть</button></div>' +
      '<p class="offer-hint">Заполните адресата и условия. Макет предпросмотра повторяет структуру предоставленного образца. Реквизиты берутся из настроек сайта; данные КП не сохраняются после закрытия.</p>' +
      '<div class="offer-fields">' + fields.map(function(f){return '<label>'+f[1]+'<input id="offer-'+f[0]+'" maxlength="300" value="'+escPdf(f[2])+'"></label>';}).join('') +
      '<label>Скидка, %<input id="offer-discount" type="number" min="0" max="100" step="0.01" value="0"></label>' +
      '<label class="offer-note-field">Примечание<textarea id="offer-note" maxlength="4000"></textarea></label></div>' +
      '<p id="offerStatus" role="status" aria-live="polite"></p><div class="offer-actions"><button id="offerPrint" type="button">Печать / сохранить PDF</button><button id="offerDownload" type="button">Скачать HTML КП</button></div><div id="offerPreview"></div></div>';
    cartOverlay.classList.remove('open');
    document.body.appendChild(wrap); document.body.classList.add('impul-offer-open');
    var focusBefore = document.activeElement;
    function close() {
      var frame = document.getElementById('offerPrintFrame'); if (frame) frame.remove();
      wrap.remove(); document.body.classList.remove('impul-offer-open');
      cartOverlay.classList.add('open');
      if (focusBefore && focusBefore.isConnected) focusBefore.focus();
    }
    wrap.querySelector('#offerClose').onclick = close;
    wrap.addEventListener('keydown', function(e) {
      if (e.key === 'Escape') { e.preventDefault(); e.stopPropagation(); close(); }
      if (e.key === 'Tab') {
        var all = Array.from(wrap.querySelectorAll('button,input,textarea')).filter(function(x){return !x.disabled;});
        var first = all[0], last = all[all.length-1];
        if (e.shiftKey && document.activeElement === first) { e.preventDefault(); last.focus(); }
        else if (!e.shiftKey && document.activeElement === last) { e.preventDefault(); first.focus(); }
      }
    });
    function field(k) { return wrap.querySelector('#offer-'+k).value.trim(); }
    function model() {
      var raw = field('discount'), discount = Number(raw);
      if (raw === '' || !isFinite(discount) || discount < 0 || discount > 100) return null;
      function cents(n) { var v = Math.round((n + Number.EPSILON) * 100); return Number.isSafeInteger(v) ? v : null; }
      var gross = 0, net = 0, invalid = false;
      var rows = quote.rows.map(function(q, i) {
        var unit = q.complete ? cents(q.unit) : null;
        var unitNet = unit === null ? null : Math.round(unit * (100-discount) / 100);
        var sum = unit === null ? null : unit * q.qty;
        var final = unitNet === null ? null : unitNet * q.qty;
        if (sum !== null && (!Number.isSafeInteger(sum) || !Number.isSafeInteger(final) || !Number.isSafeInteger(gross+sum) || !Number.isSafeInteger(net+final))) invalid = true;
        if (sum !== null) { gross += sum; net += final; }
        if (q.complete && unit === null) invalid = true;
        return {item:cart[i], quote:q, unit:unit, unitNet:unitNet, sum:final};
      });
      return invalid ? null : {rows:rows,gross:gross,net:net,saved:gross-net,discount:discount,incomplete:quote.incomplete};
    }
    function money(c) { return c === null ? 'Не рассчитано' : cartMoney(c/100); }
    function article(m) {
      var s = ADMIN.state;
      var org = s.orgName || 'ООО «Системотехника»';
      var addr = s.reqAddr || '125239, Москва, ул. Коптевская, д. 73, стр. 1';
      var tel = s.reqTel || '+7 (495) 255-03-39';
      var mail = s.reqMail || 'info@sstmk.ru';
      var site = s.reqSite || 'www.sstmk.ru';
      var vat = field('vat') || '22% включён в цену';
      var rows = m.rows.map(function(row,i) {
        var it = row.item, q = row.quote;
        var details = 'База: ' + it.base + ' · ' + String(it.kw) + ' кВт · питание ' + String(it.volt) + ' В';
        var opts = optText(it);
        if (opts && opts !== 'опции не выбраны') details += ' · Комплектация: ' + opts;
        return '<tr><td><strong>Прецизионный кондиционер ' + escPdf(it.id) + '</strong><div class="offer-small">' + escPdf(details) + '</div>' +
          (q.status ? '<div class="offer-small">' + escPdf(q.status) + '</div>' : '') + '</td><td class="offer-center">' +
          escPdf(String(q.qty)) + '</td><td class="offer-number">' + money(row.unitNet) + '</td><td class="offer-number">' + money(row.sum) + '</td></tr>';
      }).join('');
      var totalLabel = m.incomplete ? 'Сумма позиций с известной ценой (неполная)' : 'Итог с НДС ' + escPdf(vat.replace(/ включён в цену/i,''));
      var logo = 'data:image/webp;base64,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';
      return '<article class="offer-document"><header class="offer-head"><div class="offer-brand"><img src="' + logo + '" alt="Логотип System Technik"></div>' +
      '<div class="offer-seller"><strong>' + escPdf(org) + '</strong><div>' + escPdf(addr) + '</div><div>' + escPdf(tel) + ' | ' + escPdf(mail) + '</div></div><div class="offer-site">' + escPdf(site) + '</div></header>' +
      '<div class="offer-recipient"><div><strong>В компанию:</strong> ' + escPdf(field('customer') || '________________________________') + '</div><div><strong>Кому:</strong> ' + escPdf(field('recipient') || '________________________________') + '</div></div>' +
      '<h1>Коммерческое предложение' + (field('number') ? ' № ' + escPdf(field('number')) : '') + ' от ' + new Date().toLocaleDateString('ru-RU') + '</h1>' +
      '<p class="offer-intro">В ответ на обращение предлагаем Вашему вниманию следующее оборудование:</p>' +
      (m.incomplete ? '<p class="offer-warning">Не все цены определены. Полная стоимость предложения не рассчитана; неизвестные цены не считаются бесплатными.</p>' : '') +
      '<table class="offer-table"><colgroup><col style="width:49%"><col style="width:13%"><col style="width:19%"><col style="width:19%"></colgroup><thead><tr><th>Наименование</th><th>Количество</th><th>Цена с НДС ' + escPdf(vat.replace(/ включён в цену/i,'')) + '</th><th>Стоимость с НДС ' + escPdf(vat.replace(/ включён в цену/i,'')) + '</th></tr></thead><tbody>' + rows +
      '<tr class="offer-total-row"><td colspan="3">' + totalLabel + '</td><td class="offer-number offer-totals"><strong>' + money(m.net) + '</strong></td></tr></tbody></table>' +
      (m.discount > 0 ? '<p class="offer-discount">Скидка ' + m.discount.toLocaleString('ru-RU') + '% (' + money(m.saved) + ')</p>' : '') +
      '<h2>Условия поставки</h2><table class="offer-conditions"><tbody><tr><th>Срок поставки:</th><td>' + escPdf(field('delivery') || 'По согласованию') + '</td></tr>' +
      '<tr><th>Поставка:</th><td>' + escPdf(field('project') || 'Доставка до склада покупателя — по согласованию') + '</td></tr>' +
      '<tr><th>Условия оплаты:</th><td>' + escPdf(field('payment') || 'По согласованию') + '</td></tr><tr><th>Срок действия КП:</th><td>' + escPdf(field('valid') || 'По согласованию') + '</td></tr></tbody></table>' +
      (field('note') ? '<p class="offer-note">' + escPdf(field('note')) + '</p>' : '') +
      '<div class="offer-sign"><div><span>' + escPdf(field('signRole') || 'Должность') + '</span><strong>' + escPdf(org) + '</strong></div><div><span>' + escPdf(field('signName') || 'ФИО') + '</span></div></div>' +
      '<footer class="offer-requisites"><div><span>ИНН 7743857750</span><span>КПП 774301001</span><span>БИК 044525700</span></div><div><span>р/с 40702810800000062085</span><span>в АО «РАЙФФАЙЗЕНБАНК» г. Москва</span><span>корр. счёт 30101810200000000700</span></div></footer></article>';
    }
    var style = 'body{margin:0;color:#171717;background:#fff;font:14px Arial,sans-serif}.offer-document{max-width:980px;margin:auto;padding:28px 34px;overflow-wrap:anywhere;color:#171717}.offer-head{display:grid;grid-template-columns:27% 48% 25%;align-items:center;border-bottom:1px solid #b9b9b9;padding-bottom:14px;gap:12px}.offer-brand{display:flex;align-items:center;min-width:0}.offer-brand img{display:block;width:100%;max-width:230px;max-height:82px;object-fit:contain;object-position:left center}.offer-seller strong{display:block;text-transform:uppercase;margin-bottom:3px}.offer-seller{font-size:10px;line-height:1.55;border-left:1px solid #aaa;padding-left:12px}.offer-site{font-size:10px;text-align:right;border-left:1px solid #aaa;padding-left:10px}.offer-recipient{text-align:right;margin:24px 0 44px;font-size:13px;line-height:1.7}.offer-document h1{text-align:center;font-family:Georgia,serif;font-size:23px;margin:0 0 28px}.offer-intro{font-family:Georgia,serif;font-size:16px;margin:0 0 6px}.offer-table,.offer-conditions{width:100%;border-collapse:collapse;table-layout:fixed}.offer-table th,.offer-table td,.offer-conditions th,.offer-conditions td{border:1px solid #777;padding:7px;vertical-align:middle}.offer-table th{background:#d9d9d9;font-weight:normal;text-align:center}.offer-table th:first-child{text-align:left}.offer-table td{font-family:Georgia,serif;font-size:14px}.offer-table .offer-small{font:11px Arial,sans-serif;margin-top:5px}.offer-center{text-align:center}.offer-number{text-align:right;white-space:nowrap}.offer-total-row td{font-weight:bold}.offer-total-row td:first-child{text-align:right}.offer-document h2{text-align:center;font-family:Georgia,serif;font-size:18px;margin:34px 0 12px}.offer-conditions th{width:17%;background:#e2e2e2;text-align:left;font-weight:normal}.offer-conditions td{font-family:Georgia,serif}.offer-sign{display:grid;grid-template-columns:1fr 1fr;gap:30px;margin:76px 8% 52px;font-size:13px}.offer-sign>div{display:flex;flex-direction:column;gap:28px}.offer-sign>div:last-child{text-align:right}.offer-sign strong{font-weight:normal}.offer-requisites{display:grid;grid-template-columns:1fr 1fr;gap:16px;border-top:1px solid #aaa;padding-top:12px;margin:0 0 0 34%;font-size:10px;color:#555}.offer-requisites div{display:flex;flex-direction:column;gap:5px}.offer-warning{border:2px solid #b66814;padding:10px;margin:12px 0}.offer-discount{text-align:right;font-size:12px}.offer-note{white-space:pre-wrap;margin-top:18px}.offer-toolbar{display:flex;gap:12px;align-items:center;justify-content:space-between;flex-wrap:wrap}.offer-toolbar button{min-height:44px}.offer-fields{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,240px),1fr));gap:10px;margin:14px 0}.offer-fields label{display:grid;gap:5px;font-size:13px}.offer-fields input,.offer-fields textarea{width:100%;min-height:40px;box-sizing:border-box;font:inherit;padding:7px}.offer-fields textarea{min-height:75px}.offer-note-field{grid-column:1/-1}.offer-hint{font-size:12px;color:#596579}#offerPreview{margin-top:20px;border-top:2px solid #ccd3de;min-width:0}#offerPreview .offer-document{padding:22px;max-width:none;box-sizing:border-box}#offerPreview .offer-table{font-size:12px}#offerPreview .offer-table th,#offerPreview .offer-table td{overflow-wrap:anywhere;white-space:normal}#offerStatus{font-size:13px}@page{size:A4;margin:13mm}@media print{body{font-size:10pt}.offer-document{max-width:none;padding:0}.offer-sign{break-inside:avoid;margin-top:55px}.offer-requisites{break-inside:avoid}.offer-table tr{break-inside:avoid}.offer-table thead{display:table-header-group}}@media(max-width:700px){.offer-panel{padding:12px}.offer-document{padding:12px}.offer-head{grid-template-columns:1fr}.offer-seller{border-left:0;border-top:1px solid #aaa;padding:8px 0 0}.offer-brand img{max-width:190px;max-height:66px}.offer-site{text-align:left;border-left:0;padding:0}.offer-recipient{margin:20px 0 30px}.offer-document h1{font-size:19px}.offer-table th,.offer-table td{padding:4px;font-size:11px}.offer-table .offer-small{font-size:10px}.offer-requisites{margin-left:0;font-size:9px}.offer-sign{margin:48px 0 35px}}';
    function html(m) { return '<!doctype html><html lang="ru"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Коммерческое предложение — Импульс</title><style>'+style+'</style></head><body>'+article(m)+'</body></html>'; }
    function refresh() {
      var m = model();
      wrap.querySelector('#offerStatus').textContent = m ? (m.incomplete ? 'Внимание: стоимость неполная. Неизвестные цены не приравниваются к нулю.' : 'Расчёт готов. Цены показаны в формате образца; НДС отдельно не начисляется.') : 'Проверьте скидку (0–100%) и допустимый диапазон сумм.';
      wrap.querySelector('#offerPrint').disabled = !m;
      wrap.querySelector('#offerDownload').disabled = !m;
      wrap.querySelector('#offerPreview').innerHTML = m ? '<style>#offerPreview .offer-document{padding:12px;max-width:none}#offerPreview .offer-table{table-layout:fixed;width:100%;min-width:0}#offerPreview .offer-table th,#offerPreview .offer-table td{white-space:normal;overflow-wrap:anywhere;word-break:break-word}#offerPreview .offer-table td.offer-number{white-space:normal;overflow-wrap:anywhere;word-break:break-all;min-width:0}#offerPreview .offer-table th,#offerPreview .offer-table td{min-width:0}#offerPreview .offer-brand{min-width:0;max-width:100%}#offerPreview .offer-brand img{display:block;width:100%;max-width:100%;height:auto;max-height:66px;object-fit:contain;object-position:left center}#offerPreview .offer-requisites{margin-left:0;grid-template-columns:repeat(2,minmax(0,1fr))}#offerPreview .offer-requisites span,#offerPreview .offer-seller,#offerPreview .offer-site,#offerPreview .offer-sign{min-width:0;overflow-wrap:anywhere;word-break:break-word}#offerPreview .offer-sign{margin-top:45px}</style>'+article(m) : '';
      return m;
    }
    wrap.querySelector('.offer-fields').addEventListener('input',refresh);
    wrap.querySelector('#offerDownload').onclick = function() {
      var m = refresh(); if (!m) return;
      var u = URL.createObjectURL(new Blob([html(m)],{type:'text/html;charset=utf-8'}));
      var a = document.createElement('a'); a.href = u; a.download = 'Коммерческое предложение Импульс.html'; a.click();
      setTimeout(function(){URL.revokeObjectURL(u);},1000);
    };
    wrap.querySelector('#offerPrint').onclick = function() {
      var m = refresh(); if (!m) return;
      var old = document.getElementById('offerPrintFrame'); if (old) old.remove();
      var f = document.createElement('iframe'); f.id = 'offerPrintFrame'; f.title = 'Печать коммерческого предложения';
      f.style.cssText = 'position:fixed;left:-10000px;top:0;width:800px;height:1100px;border:0';
      f.onload = function(){f.contentWindow.focus();f.contentWindow.print();};
      f.srcdoc = html(m); document.body.appendChild(f);
    };
    refresh(); wrap.querySelector('#offer-number').focus();
  }
