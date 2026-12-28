/* Опросный лист: локальный черновик, не отправка заявки. */
(function () {
  'use strict';
  var root = document.getElementById('page-survey');
  if (!root || !document.getElementById('surveyCartSnapshot')) return;
  var KEY = 'impul_survey_draft_v1', CART = 'impul_site_cart_v1';
  var fields = Array.from(root.querySelectorAll('.section input, .section select, .section textarea')).filter(function (el) { return !el.closest('#submit-section'); });
  function value(el) {
    if (el.type === 'checkbox' || el.type === 'radio') return el.checked;
    if (el.tagName === 'SELECT') return Array.from(el.options).map(function (op) { return op.selected; });
    return el.value;
  }
  function set(el, v) {
    if (el.type === 'checkbox' || el.type === 'radio') { if (typeof v === 'boolean') el.checked = v; }
    else if (el.tagName === 'SELECT') { if (Array.isArray(v) && v.length === el.options.length && v.every(function (s) { return typeof s === 'boolean'; })) Array.from(el.options).forEach(function (op, i) { op.selected = v[i]; }); }
    else if (typeof v === 'string') el.value = v;
  }
  var keys = fields.map(function (el) {
    var sec = el.closest('.section');
    return sec.id + ':' + Array.from(sec.querySelectorAll('input, select, textarea')).indexOf(el) + ':' + el.tagName + ':' + el.type;
  });
  function initialValue(el) {
    // Browser session restoration can run before this script. Clear to markup
    // defaults, never to the values restored by the browser or a prior draft.
    if (el.type === 'checkbox' || el.type === 'radio') return el.defaultChecked;
    if (el.tagName === 'SELECT') {
      var selected = Array.from(el.options).map(function (op) { return op.defaultSelected; });
      if (!el.multiple && !selected.some(Boolean) && selected.length) {
        var first = Array.from(el.options).findIndex(function (op) { return !op.disabled && !(op.parentElement.tagName === 'OPTGROUP' && op.parentElement.disabled); });
        if (first >= 0) selected[first] = true;
      }
      return selected;
    }
    return el.defaultValue;
  }
  var signature = keys.join('|'), defaults = fields.map(initialValue), source = null, conflict = false, observedRaw = null, storageReady = false;
  var box = document.createElement('div');
  box.className = 'sub no-print';
  box.innerHTML = '<p class="hint">Черновик автоматически сохраняется только в этом браузере, включая контакты и комплектацию. Это не отправка заявки. На общем компьютере после работы очистите черновик. В приватном режиме сохранение может быть временным.</p><p id="surveyDraftStatus" role="status" aria-live="polite"></p><button id="surveyDraftClear" type="button">Очистить черновик и поля листа</button>';
  document.getElementById('submit-section').appendChild(box);
  var status = document.getElementById('surveyDraftStatus');
  var snapshotStatus = document.createElement('p');
  snapshotStatus.id = 'surveySnapshotStatus'; snapshotStatus.className = 'hint'; snapshotStatus.setAttribute('role', 'status');
  document.getElementById('surveyCartSnapshot').parentElement.appendChild(snapshotStatus);
  var button = document.getElementById('surveyDraftClear'); button.style.minHeight = '44px';
  function cartRaw() { return localStorage.getItem(CART) || '[]'; }
  function checkSnapshot() {
    if (!document.getElementById('surveyCartSnapshot').value) { snapshotStatus.textContent = ''; return; }
    try {
      snapshotStatus.textContent = source === null ? 'Связь снимка с корзиной неизвестна. При необходимости повторите перенос.' : source !== cartRaw() ? 'Корзина изменилась после переноса. Снимок в листе не обновлён: повторите перенос из корзины, если нужна новая комплектация.' : 'Снимок соответствует составу корзины на момент последнего переноса. Цены и сроки перед заявкой нужно проверить.';
    } catch (e) { snapshotStatus.textContent = 'Не удалось сравнить снимок с корзиной. Проверьте комплектацию вручную.'; }
  }
  function conflictStatus() {
    status.textContent = 'Черновик изменён или удалён в другой вкладке. Автосохранение и очистка приостановлены. Поля этой вкладки не изменены; скопируйте нужный текст и перезагрузите страницу.';
  }
  function mayWrite() {
    if (conflict) { conflictStatus(); return false; }
    var current = localStorage.getItem(KEY);
    if (!storageReady || current !== observedRaw) {
      conflict = true; conflictStatus(); return false;
    }
    return true;
  }
  function save() {
    if (conflict) { status.textContent = 'Черновик изменён в другой вкладке. Автосохранение приостановлено, поля этой вкладки сохранены на экране. Скопируйте нужный текст и перезагрузите страницу перед продолжением.'; return; }
    var at = new Date().toISOString();
    try {
      if (!mayWrite()) return;
      var serialized = JSON.stringify({version: 1, signature: signature, values: fields.map(value), cartSource: source, savedAt: at});
      localStorage.setItem(KEY, serialized);
      observedRaw = serialized;
      status.textContent = 'Черновик сохранён в этом браузере (' + new Date(at).toLocaleString('ru-RU') + '). Заявка не отправлена.';
    } catch (e) { status.textContent = 'Не удалось сохранить черновик в браузере. Поля остаются на экране; сохраните текст или PDF до закрытия страницы.'; }
    checkSnapshot();
  }
  try {
    var raw = localStorage.getItem(KEY);
    observedRaw = raw; storageReady = true;
    if (raw) {
      var draft = JSON.parse(raw);
      if (!draft || draft.version !== 1 || draft.signature !== signature || !Array.isArray(draft.values) || draft.values.length !== fields.length) throw new Error('incompatible');
      var valid = fields.every(function (el, i) { var v = draft.values[i]; return el.type === 'checkbox' || el.type === 'radio' ? typeof v === 'boolean' : el.tagName === 'SELECT' ? Array.isArray(v) && v.length === el.options.length && v.every(function (x) { return typeof x === 'boolean'; }) : typeof v === 'string'; });
      if (!valid) throw new Error('invalid values');
      fields.forEach(function (el, i) { set(el, draft.values[i]); });
      source = typeof draft.cartSource === 'string' ? draft.cartSource : null;
      status.textContent = 'Черновик восстановлен из этого браузера. Проверьте данные перед подготовкой заявки. Заявка не отправлена.';
    } else status.textContent = 'Автосохранение включено: изменения останутся в этом браузере.';
  } catch (e) { status.textContent = 'Не удалось восстановить черновик: данные недоступны, повреждены или форма обновилась. Поля не изменены; новое заполнение создаст новый черновик.'; }
  root.addEventListener('input', function (e) { if (fields.indexOf(e.target) >= 0) save(); });
  root.addEventListener('change', function (e) { if (fields.indexOf(e.target) >= 0) save(); });
  document.addEventListener('click', function (e) {
    if (!e.target.closest || !e.target.closest('#cartToSurvey')) return;
    var overlay = document.getElementById('cartOverlay');
    if (!overlay || overlay.classList.contains('open') || !document.getElementById('surveyCartSnapshot').value) return;
    try { source = cartRaw(); } catch (err) { source = null; }
    save();
  });
  button.addEventListener('click', function () {
    if (conflict) { conflictStatus(); return; }
    if (!window.confirm('Очистить все поля опросного листа и локальный черновик? Корзина и настройки сайта останутся.')) return;
    try {
      if (!mayWrite()) return;
      localStorage.removeItem(KEY);
      observedRaw = null;
    }
    catch (e) { status.textContent = 'Не удалось удалить сохранённый черновик. Очистите данные сайта в настройках браузера; поля пока не изменены.'; return; }
    fields.forEach(function (el, i) { set(el, defaults[i]); });
    source = null; conflict = false;
    document.getElementById('sendStatus').textContent = '';
    status.textContent = 'Черновик и поля листа очищены. Корзина и настройки сайта не изменены.';
    checkSnapshot();
  });
  window.addEventListener('storage', function (e) {
    if (e.storageArea !== localStorage) return;
    if (e.key === CART || e.key === null) checkSnapshot();
    if (e.key === KEY || e.key === null) {
      try {
        if (storageReady && localStorage.getItem(KEY) === observedRaw) return;
      } catch (err) { /* Сохранение и очистка также проверяют доступность хранилища. */ }
      conflict = true; conflictStatus();
    }
  });
  var count = document.getElementById('cartCount');
  if (count) new MutationObserver(checkSnapshot).observe(count, {childList: true, characterData: true, subtree: true});
  window.addEventListener('pageshow', checkSnapshot);
  checkSnapshot();
})();


