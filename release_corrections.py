"""Проверенный выпуск корзины, мобильного интерфейса и опросного листа.
Применяется после базовых исправлений. Только бизнес-интерфейс; сервер не меняет.
"""
from cart_corrections import correct_cart

CSS = r'''/* Этап 03: диалоги и сенсорные элементы. */
body.impul-dialog-open { overflow: hidden; }
.cart-overlay { overscroll-behavior: contain; }
.cart-modal { overscroll-behavior: contain; overflow-wrap: anywhere; }
.cart-modal .ci-head > span { min-width: 0; max-width: 100%; }
.cart-modal .opt-grid label { max-width: 100%; }
.cart-modal .opt-grid input { flex-shrink: 0; }
@supports (height: 100dvh) {
  .cart-overlay { padding-top: 4dvh; padding-bottom: 4dvh; }
  .cart-modal { max-height: 92dvh; }
}
@media (max-width: 720px) {
  .cart-modal { padding: 16px; max-width: 100%; }
  .cart-modal input:not([type=checkbox]), .cart-modal select { font-size: 16px; min-height: 44px; }
  .cart-modal button, .add-cart-btn, #cartBtn { min-height: 44px; }
  .cart-modal .ci-del { min-width: 44px; min-height: 44px; }
  .cart-modal .opt-grid label { min-height: 44px; padding: 8px 10px; }
  .cart-modal .cart-btns > button { max-width: 100%; white-space: normal; }
}

@media (prefers-reduced-motion: reduce) { html { scroll-behavior: auto; } }

@media (max-width: 720px) {
  .brand > div { min-width: 0; }
  .brand img { max-width: 70px; width: auto; flex-shrink: 0; }
  .brand .tm { overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
  nav.main-nav { grid-template-columns: repeat(3, minmax(0, 1fr)); }
  main { padding-bottom: calc(190px + env(safe-area-inset-bottom)); }
}

@media (max-width: 720px) {
  #page-products .cards { grid-template-columns: minmax(0, 1fr); }
  #page-products .card { min-width: 0; overflow-wrap: anywhere; }
}
'''

MODAL = r'''/* Этап 03: управление доступностью диалогов корзины и комплектации. */
(function () {
  var overlays = Array.from(document.querySelectorAll('.cart-overlay'));
  var active = null, returnFocus = null;
  function controls(el) {
    return Array.from(el.querySelectorAll('button, input, select, textarea, a[href], [tabindex="0"]')).filter(function (e) { return !e.disabled && e.getClientRects().length; });
  }
  function sync() {
    var next = overlays.filter(function (el) { return el.classList.contains('open'); }).pop() || null;
    document.body.classList.toggle('impul-dialog-open', !!next);
    if (next) {
      var modal = next.querySelector('.cart-modal');
      if (modal) {
        modal.setAttribute('role', 'dialog'); modal.setAttribute('aria-modal', 'true');
        var title = modal.querySelector('h3');
        if (title) { title.id = 'impul-dialog-title-' + overlays.indexOf(next); modal.setAttribute('aria-labelledby', title.id); }
      }
      if (!active) returnFocus = document.activeElement;
      if (next !== active || !next.contains(document.activeElement)) {
        var first = controls(next)[0]; if (first) first.focus({preventScroll: true});
      }
    } else if (active && returnFocus && returnFocus.isConnected) {
      returnFocus.focus({preventScroll: true}); returnFocus = null;
    }
    active = next;
  }
  var observer = new MutationObserver(sync);
  overlays.forEach(function (el) { observer.observe(el, {attributes: true, attributeFilter: ['class'], childList: true}); });
  document.addEventListener('keydown', function (e) {
    if (!active) return;
    if (e.key === 'Escape') { e.preventDefault(); active.classList.remove('open'); sync(); }
    if (e.key === 'Tab') {
      var list = controls(active); if (!list.length) return;
      var i = list.indexOf(document.activeElement);
      if (e.shiftKey && i <= 0) { e.preventDefault(); list[list.length - 1].focus(); }
      else if (!e.shiftKey && (i === list.length - 1 || i < 0)) { e.preventDefault(); list[0].focus(); }
    }
  });
  sync();
})();
'''

CSV = r'''function cartCsv() {
  var cart = cartRead();
  if (!cart.length) { alert('Корзина пуста'); return; }
  var optPrices = adminState().optPrices || {};
  var rows = [['Модель', 'База', 'Мощность, кВт', 'Расход воздуха, м³/ч', 'Питание, В', 'Кол-во', 'Цена блока', 'Известная стоимость опций за шт', 'Цена комплектации за шт', 'Сумма позиции', 'Опции и протоколы', 'Раздача воздуха', 'Примечание', 'Статус цены']];
  var quote = window.impulCartQuote(cart, priceOf, optPrices);
  function money(n) { return n == null ? '' : n.toFixed(2); }
  for (var n = 0; n < cart.length; n++) {
    var it = cart[n], row = quote.rows[n];
    if (row.error) { alert('Позиция ' + (n + 1) + ': ' + row.error); return; }
    var keys = (it.opts || []).concat(it.protos || []), air = '';
    MODELS.forEach(function (model) { if (model.id === it.id) air = model.air; });
    rows.push([it.id, it.base, Number(it.kw).toFixed(1), air, it.volt, row.qty, money(row.base), money(row.options), money(row.unit), money(row.sum), keys.join('; '), it.airFlow || '', it.note || '', row.status]);
  }
  var summary = new Array(14).fill('');
  summary[0] = quote.incomplete ? 'СУММА ПОЗИЦИЙ С ИЗВЕСТНОЙ ЦЕНОЙ' : 'ИТОГО';
  summary[9] = money(quote.total);
  summary[13] = quote.incomplete ? 'Неполная сумма: есть позиции без полной цены' : 'Все позиции рассчитаны';
  rows.push(summary);
  var csv = '\uFEFF' + rows.map(function (row) {
    return row.map(function (cell) { return '"' + String(cell == null ? '' : cell).replace(/"/g, '""') + '"'; }).join(';');
  }).join('\r\n');
  var blobUrl = URL.createObjectURL(new Blob([csv], { type: 'text/csv;charset=utf-8' }));
  var a = document.createElement('a');
  a.href = blobUrl;
  a.download = 'impul_spec_' + new Date().toISOString().slice(0, 10) + '.csv';
  document.body.appendChild(a); a.click(); a.remove();
  setTimeout(function () { URL.revokeObjectURL(blobUrl); }, 60000);
  track('export', String(cart.length));
}'''

SURVEY = r'''  /* Выпуск 2026-12-24: состав корзины хранится отдельно от комментария. */
  var surveySnapshot = document.createElement('div');
  surveySnapshot.className = 'sub';
  surveySnapshot.innerHTML = '<label for="surveyCartSnapshot">Перенесённая комплектация (по позициям)</label><textarea id="surveyCartSnapshot" readonly rows="8" style="width:100%;box-sizing:border-box" aria-describedby="surveyCartHelp"></textarea><p id="surveyCartHelp" class="hint">Это снимок корзины на момент переноса, не текущая корзина. Повторный перенос заменяет снимок, не меняя ваш комментарий и ручной выбор опций.</p>';
  document.getElementById('sec-6').appendChild(surveySnapshot);
  function surveyHasContent() {
    return Array.from(document.querySelectorAll('#page-survey .section input, #page-survey .section textarea, #page-survey .section select')).some(function (el) {
      if (el.closest('#submit-section')) return false;
      if (el.type === 'checkbox' || el.type === 'radio') return el.checked !== el.defaultChecked;
      if (el.tagName === 'SELECT') return Array.from(el.options).some(function (op) { return op.selected !== op.defaultSelected && !(!Array.from(el.options).some(function (o) { return o.defaultSelected; }) && el.selectedIndex === 0); });
      return fmt(el.value) !== fmt(el.defaultValue);
    });
  }
  function surveyCanSend() {
    var status = document.getElementById('sendStatus');
    if (!surveyHasContent()) { status.textContent = 'Лист пуст — заполните хотя бы одно поле или перенесите корзину.'; return false; }
    var email = document.querySelector('#sec-1 input[type=email]');
    var tel = document.querySelector('#sec-1 input[type=tel]');
    if (!fmt(email.value) && !fmt(tel.value)) { status.textContent = 'Укажите e-mail или телефон для обратной связи.'; email.focus(); return false; }
    if (fmt(email.value) && !email.checkValidity()) { status.textContent = 'Проверьте e-mail для обратной связи.'; email.focus(); return false; }
    if (fmt(tel.value) && tel.value.replace(/\D/g, '').length < 7) { status.textContent = 'Проверьте телефон: укажите номер с кодом города или оператора.'; tel.focus(); return false; }
    return true;
  }
'''

TRANSFER = r'''  function cartToSurvey() {
    if (!cart.length) return;
    var qty = cart.reduce(function (n, it) { return n + Number(it.units); }, 0);
    if (!Number.isSafeInteger(qty) || qty < 1 || cart.some(function (it) { return !Number.isSafeInteger(Number(it.units)) || Number(it.units) < 1; })) {
      document.getElementById('cartStatus').textContent = 'Проверьте количество блоков перед переносом.'; return;
    }
    var fields = document.querySelectorAll('#sec-6 > .grid > .field');
    fields[1].querySelector('input').value = cart.map(function (it) { return it.id + ' ×' + it.units; }).join('; ');
    fields[2].querySelector('input').value = qty;
    var series = Array.from(new Set(cart.map(function (it) { return it.series; })));
    fields[0].querySelector('select').selectedIndex = series.length === 1 && ({P:0,IR:1,S:2,L:3})[series[0]] != null ? ({P:0,IR:1,S:2,L:3})[series[0]] : 4;
    document.getElementById('surveyCartSnapshot').value = cartText();
    cartOverlay.classList.remove('open');
    location.hash = '#survey'; route();
    document.getElementById('sendStatus').textContent = 'Комплектация перенесена. Проверьте снимок по позициям; ручные опции и комментарий сохранены. Заявка ещё не отправлена.';
    requestAnimationFrame(function () { fields[1].querySelector('input').focus(); });
  }
'''

def correct_release(name, text):
    if name == 'css/01-root.css':
        return text + CSS
    if name == 'js/09-quizShufflePick.js':
        return text + MODAL
    if name == 'js/07-xsLoad.js':
        a = text.index('function cartCsv()')
        b = text.index('\n}', a) + 2
        return text[:a] + CSV + text[b:]
    if name != 'js/01-fmt.js':
        return text
    text = correct_cart(name, text)
    old = "      var qty = Math.max(1, parseInt(document.getElementById('optQty').value, 10) || 1);"
    assert text.count(old) == 1
    text = text.replace(old, "      var qty = Number(document.getElementById('optQty').value);\n      if (!Number.isSafeInteger(qty) || qty < 1) { document.getElementById('optStatus').textContent = 'Количество: требуется целое число от 1 в безопасном диапазоне.'; document.getElementById('optQty').focus(); return; }")
    anchor = "      '<div class=\"cart-btns\"><button class=\"prim\" id=\"optAdd\""
    assert text.count(anchor) == 1
    text = text.replace(anchor, "      '<p id=\"optStatus\" role=\"status\" aria-live=\"polite\"></p>' +\n" + anchor)
    text = text.replace('  function collect() {', SURVEY + '\n  function collect() {')
    anchor = "    return lines.join('\\n');"
    i = text.index(anchor, text.index('  function collect()'))
    text = text[:i] + "    var snapshot = document.getElementById('surveyCartSnapshot').value;\n    if (snapshot) lines.push('=== Комплектация по позициям (снимок корзины) ===', snapshot, '');\n" + text[i:]
    anchor = "  document.getElementById('sendBtn').addEventListener('click', function () {"
    assert text.count(anchor) == 1
    text = text.replace(anchor, anchor + '\n    if (!surveyCanSend()) return;')
    a = text.index('  function cartToSurvey()')
    b = text.index("  document.getElementById('cartBtn')", a)
    return text[:a] + TRANSFER + '\n' + text[b:]
