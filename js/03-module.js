
(function () {
  window.addEventListener('error', function (e) {
    var el = document.getElementById('jsErrorBanner');
    if (!el) {
      el = document.createElement('div');
      el.id = 'jsErrorBanner';
      el.style.cssText = 'position:fixed;left:12px;bottom:12px;z-index:3000;max-width:540px;background:#fdeaea;border:1px solid #b03030;border-radius:10px;padding:10px 14px;font:13px/1.4 sans-serif;color:#7a1010;box-shadow:0 6px 20px rgba(0,0,0,.25);';
      document.body.appendChild(el);
    }
    el.textContent = 'Ошибка скрипта на странице: ' + e.message + ' (строка ' + (e.lineno || '?') + ', символ ' + (e.colno || '?') + ')';
  });

  document.querySelectorAll('main table').forEach(function (tb) {
    if (!tb.parentElement || tb.parentElement.classList.contains('table-wrap')) return;
    var w = document.createElement('div');
    w.className = 'table-wrap';
    tb.parentNode.insertBefore(w, tb);
    w.appendChild(tb);
  });
})();
