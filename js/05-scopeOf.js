
/* ============ Редактор контента (сборка 2.1) ============
  Правка любого видимого текста/значения прямо на странице.
  Хранение: localStorage «impulse_content_v1»: { ключ: { orig, text } }.
  Применение при загрузке: текст по пути структуры подменяется, если оригинал совпал.
  Экспорт/импорт JSON — перенос правок между файлами и машинами.
  Кнопка «✎ Контент» — вход/выход из режима правки.
=========================================================== */
(function () {
  var STORE = 'impulse_content_v1';
  var load = function () { try { return JSON.parse(localStorage.getItem(STORE) || '{}') || {}; } catch (e) { return {}; } };
  var save = function (o) { try { localStorage.setItem(STORE, JSON.stringify(o)); } catch (e) {} };
  var store = load();
  var editOn = false, pending = 0;

  var SKIP_TAGS = { SCRIPT: 1, STYLE: 1, CANVAS: 1, TEXTAREA: 1, INPUT: 1, SELECT: 1, OPTION: 1, NOSCRIPT: 1 };
  var OUT_ID = /(?:Out|Status|Report)$/;

  function scopeOf(el) {
    var n = el;
    while (n && n !== document.body) {
      if (n.id && /^page-[a-z-]+$/.test(n.id)) return n.id;
      if (n.classList && n.classList.contains('main-nav')) return 'nav';
      if (n.tagName === 'FOOTER') return 'footer';
      if (n.id === 'adminPanel' || n.id === 'ceToolbar') return null;
      n = n.parentNode;
    }
    return 'body';
  }

  function pathKey(el) {
    var scope = scopeOf(el);
    if (!scope) return null;
    var parts = [], n = el;
    while (n && n !== document.body) {
      if (n.id && /^page-[a-z-]+$/.test(n.id)) break;
      if (n.classList && n.classList.contains('main-nav')) break;
      if (n.tagName === 'FOOTER') break;
      var tag = n.tagName, idx = 1, p = n.parentNode, c = p.firstChild;
      while (c) { if (c !== n && c.nodeType === 1 && c.tagName === tag) idx++; c = c.nextSibling; }
      parts.unshift(tag.toLowerCase() + ':' + idx);
      if (n === p.firstChild && !(n.nextSibling && n.nextSibling.nodeType === 1)) {} 
      if (p.id && /^page-[a-z-]+$/.test(p.id) || p.classList && p.classList.contains('main-nav') || p.tagName === 'FOOTER' || p === document.body) break;
      n = p;
    }
    if (n === document.body) return null;
    return scope + '#' + parts.join('>');
  }

  function findByKey(key) {
    var m = key.split('#'); if (m.length < 2) return null;
    var scopeId = m[0], parts = m[1] ? m[1].split('>') : [];
    var root = scopeId === 'nav' ? document.querySelector('nav.main-nav') : scopeId === 'footer' ? document.querySelector('footer.site-footer') : document.getElementById(scopeId === 'body' ? 'x' : scopeId);
    if (!root) return null;
    var el = root, lastIsDirect = true;
    if (parts.length === 0) return null;
    for (var i = 0; i < parts.length; i++) {
      var seg = parts[i].split(':'); var tag = seg[0], idx = parseInt(seg[1], 10) || 1;
      var kids = el.children, count = 0, found = null;
      for (var k = 0; k < kids.length; k++) {
        if (kids[k].tagName.toLowerCase() === tag) { count++; if (count === idx) { found = kids[k]; break; } }
      }
      if (!found) return null;
      el = found;
    }
    return el;
  }

  function textOnly(el) {
    for (var c = el.firstChild; c; c = c.nextSibling) if (c.nodeType === 1) return false;
    return true;
  }

  function editableHost(el) {
    var cur = el;
    while (cur && cur !== document.body) {
      if (SKIP_TAGS[cur.tagName]) return null;
      if (cur.id && OUT_ID.test(cur.id)) return null;
      if (cur.id === 'adminPanel' || cur.id === 'ceToolbar' || cur.id === 'ceBtn' || cur.id === 'adminBtn') return null;
      if (cur.classList && (cur.classList.contains('table-wrap') && false)) return null;
      if (!cur.parentNode) return null;
      if (textOnly(cur) && !SKIP_TAGS[cur.tagName]) return cur;
      cur = cur.parentNode;
    }
    return null;
  }

  function inScope(el) {
    var s = scopeOf(el);
    return s && s !== 'body';
  }

  function applyOverrides() {
    var keys = Object.keys(store), applied = 0, skipped = 0;
    keys.forEach(function (key) {
      var rec = store[key];
      if (!rec || typeof rec.text !== 'string') return;
      var el = findByKey(key);
      if (!el) { skipped++; return; }
      var isPh = el.tagName === 'INPUT';
      var cur = isPh ? (el.getAttribute('placeholder') || '') : (typeof rec.html === 'string' ? el.innerHTML : el.textContent);
      if (rec.orig !== cur) { skipped++; return; }
      if (isPh) el.setAttribute('placeholder', rec.text);
      else if (typeof rec.html === 'string') el.innerHTML = rec.html;
      else el.textContent = rec.text;
      el.__ceSource = rec.orig;
      applied++;
    });
    if (skipped) console.log('[Контент] применено ' + applied + ', пропущено (структура изменилась) ' + skipped);
  }

  function reqRefresh(el) {
    if (!el.hasAttribute('data-req')) return;
    var kind = el.getAttribute('data-req'), val = el.textContent;
    if (kind === 'tel') el.href = 'tel:' + val.replace(/[^+\\d]/g, '');
    if (kind === 'mail') el.href = 'mailto:' + val;
    if (kind === 'site') el.href = val.indexOf('http') === 0 ? val : 'https://' + val;
  }

  function markEditable() {
    var scopes = document.querySelectorAll('#page-home, #page-products, #page-usecases, #page-select, #page-eng, #page-survey, #page-norms, #page-downloads, #page-journal, #page-contacts');
    scopes.forEach(function (page) {
      if (page.hidden) return;
      page.querySelectorAll('h1,h2,h3,h4,p,li,td,th,label,button,small,strong,b,span').forEach(function (el) {
        if (SKIP_TAGS[el.tagName]) return;
        if (el.id && OUT_ID.test(el.id)) return;
        if (el.closest && el.closest('#adminPanel,#ceToolbar,#ceBtn,#adminBtn')) return;
        if (!el.closest || !el.closest('main')) return;
        var t = (el.textContent || '').trim();
        if (!t) return;
        el.classList.add('ce-on');
      });
    });
    document.querySelectorAll('nav.main-nav a').forEach(function (el) { el.classList.add('ce-on'); });
    var footer = document.querySelector('footer.site-footer');
    if (footer) footer.querySelectorAll('h3,p,span,b,small,a').forEach(function (el) {
      var t = (el.textContent || '').trim();
      if (t) el.classList.add('ce-on');
    });
  }

  function clearMarks() {
    document.querySelectorAll('.ce-on,.ce-done').forEach(function (el) {
      el.classList.remove('ce-on', 'ce-done');
      el.removeAttribute('contenteditable');
    });
  }

  var toolbar;
  function ensureToolbar() {
    if (toolbar) return;
    toolbar = document.createElement('div');
    toolbar.id = 'ceToolbar';
    toolbar.innerHTML =
      '<div class="ce-head">✎ Правка контента</div>' +
      '<div>Кликните по любому тексту — он станет редактируемым (пунктирная рамка). Enter — сохранить, Esc — отменить. Кнопки и ссылки в режиме правки работают как обычно; чтобы изменить их текст — Alt+клик по ним. Списки выбора (select) и числа в калькуляторах правятся в исходнике/панели.</div>' +
      '<div class="ce-row" style="margin-top:10px;">' +
      '<button id="ceDone" type="button">Готово</button>' +
      '<button id="ceExport" type="button">Экспорт правок</button>' +
      '<button id="ceImport" type="button">Импорт правок</button>' +
      '<button id="ceReset" type="button" style="color:#a02020;">Сбросить всё</button>' +
      '</div>' +
      '<div class="ce-row"><input type="file" id="ceImportFile" accept=".json,application/json" style="display:none;"></div>' +
      '<div id="ceStatus" style="margin-top:8px;color:var(--muted);font-size:12px;"></div>';
    document.body.appendChild(toolbar);
    document.getElementById('ceDone').addEventListener('click', toggleEdit);
    document.getElementById('ceExport').addEventListener('click', doExport);
    document.getElementById('ceImport').addEventListener('click', function () { document.getElementById('ceImportFile').click(); });
    document.getElementById('ceImportFile').addEventListener('change', doImport);
    document.getElementById('ceReset').addEventListener('click', doReset);
  }

  function status(msg) { var st = document.getElementById('ceStatus'); if (st) st.textContent = msg; }

  function updateStatus() {
    status(pending ? 'Несохранённых правок: ' + pending + ' — нажмите «Готово», чтобы сохранить и выйти из режима.' : 'Все правки сохраняются автоматически при выходе из текста. Правок в сессии: ' + pending);
  }

  function doExport() {
    var blob = new Blob([JSON.stringify(store, null, 2)], { type: 'application/json' });
    var a = document.createElement('a');
    a.href = URL.createObjectURL(blob);
    a.download = 'impulse_content_edits.json';
    document.body.appendChild(a); a.click(); a.remove();
    status('Экспортировано правок: ' + Object.keys(store).length);
  }

  function doImport(ev) {
    var f = ev.target.files && ev.target.files[0];
    if (!f) return;
    var r = new FileReader();
    r.onload = function () {
      try {
        var data = JSON.parse(r.result);
        if (data && typeof data === 'object') {
          var n = 0;
          Object.keys(data).forEach(function (k) { if (data[k] && typeof data[k].text === 'string') { store[k] = data[k]; n++; } });
          save(store); applyOverrides();
          status('Импортировано правок: ' + n + '. Обновите страницу, чтобы увидеть все правки на всех разделах.');
        } else status('Файл не распознан: нужен JSON, экспортированный этим же редактором.');
      } catch (e) { status('Ошибка импорта: ' + e.message); }
    };
    r.readAsText(f);
    ev.target.value = '';
  }

  function doReset() {
    if (!confirm('Удалить ВСЕ сохранённые правки контента на этом компьютере? Отменить будет нельзя.')) return;
    store = {}; save(store);
    status('Все правки удалены. Обновите страницу (F5), чтобы вернуть исходные тексты.');
  }

  function commit(el) {
    var key = pathKey(el);
    if (!key) return;
    var isPh = el.tagName === 'INPUT';
    var composite = el.children.length > 0;
    var orig = el.getAttribute('data-ce-orig');
    el.removeAttribute('data-ce-orig');
    if (orig === null) return;
    var txt, html = null;
    if (isPh) { txt = el.getAttribute('placeholder') || ''; el.removeAttribute('data-ce-placeholder'); }
    else if (composite) { txt = el.innerHTML; html = txt; }
    else { txt = el.textContent.replace(/\s+/g, ' ').trim(); }
    if (txt === orig) {
      if (store[key] && store[key].orig === orig) { delete store[key]; save(store); }
      el.classList.remove('ce-done');
      updateStatus();
      return;
    }
    store[key] = { orig: orig, text: txt };
    if (composite) store[key].html = html;
    save(store);
    el.__ceSource = orig;
    if (isPh) el.setAttribute('placeholder', txt);
    el.classList.add('ce-done');
    reqRefresh(el);
    pending++;
    updateStatus();
  }

  function activate(el) {
    var isPh = el.tagName === 'INPUT';
    if (isPh) {
      el.setAttribute('data-ce-placeholder', '1');
      el.setAttribute('data-ce-orig', el.__ceSource !== undefined ? el.__ceSource : (el.getAttribute('placeholder') || ''));
      var v = prompt('Новый placeholder:', el.getAttribute('placeholder') || '');
      if (v === null) { el.removeAttribute('data-ce-placeholder'); el.removeAttribute('data-ce-orig'); return; }
      el.setAttribute('placeholder', v);
      commit(el);
      return;
    }
    var composite = el.children.length > 0;
    el.setAttribute('contenteditable', 'true');
    el.setAttribute('data-ce-orig', el.__ceSource !== undefined ? el.__ceSource : (composite ? el.innerHTML : el.textContent));
    el.focus();
    var sel = window.getSelection && window.getSelection();
    if (sel) { try { var r = document.createRange(); r.selectNodeContents(el); sel.removeAllRanges(); sel.addRange(r); } catch (e) {} }
  }

  var INTERACTIVE = 'a[href],button,input,select,textarea,label';
  document.addEventListener('click', function (ev) {
    if (!editOn) return;
    var t = ev.target;
    if (t.closest && (t.closest('#ceToolbar') || t.closest('#ceBtn') || t.closest('#adminBtn') || t.closest('#adminPanel'))) return;
    var interactive = t.closest && t.closest(INTERACTIVE);
    var host = t.closest && t.closest('.ce-on');
    if (interactive && !ev.altKey) return; /* кнопки/ссылки/чекбоксы работают как обычно; правка текста — Alt+клик */
    if (!host || host.getAttribute('contenteditable') === 'true') return;
    ev.preventDefault();
    ev.stopPropagation();
    host.setAttribute('data-ce-editing', '1');
    activate(host);
    var done = function () {
      host.removeEventListener('blur', done);
      host.removeAttribute('data-ce-editing');
      commit(host);
    };
    host.addEventListener('blur', done);
    host.addEventListener('keydown', function (e) {
      if (e.key === 'Enter' && !e.shiftKey) { e.preventDefault(); host.blur(); }
      if (e.key === 'Escape') {
        if (host.children.length) host.innerHTML = host.getAttribute('data-ce-orig') || '';
        else host.textContent = host.getAttribute('data-ce-orig') || '';
        host.blur();
      }
      e.stopPropagation();
    });
  }, true);

  function toggleEdit() {
    editOn = !editOn;
    document.body.classList.toggle('ce-edit', editOn);
    ensureToolbar();
    toolbar.style.display = editOn ? '' : 'none';
    var btn = document.getElementById('ceBtn');
    btn.textContent = editOn ? '✓ Готово' : '✎ Контент';
    if (editOn) {
      markEditable();
      pending = 0;
      updateStatus();
    } else {
      clearMarks();
      status('');
    }
  }

  document.getElementById('ceBtn').addEventListener('click', toggleEdit);
  window.addEventListener('load', function () {
    if (!editOn) applyOverrides();
  });
  applyOverrides();
})();
