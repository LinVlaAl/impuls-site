
/* Скрытый доступ: 3 быстрых нажатия на логотип (левый верхний угол) — редактор контента,
   3 быстрых нажатия на надпись «ИМПУЛЬС» — панель администратора. Плавающие кнопки убраны. */
(function () {
  function multiTap(el, cb, stopAlways) {
    if (!el) return;
    var n = 0, t = 0;
    el.style.cursor = 'pointer';
    el.addEventListener('click', function (e) {
      if (stopAlways) e.stopPropagation();
      var now = Date.now();
      if (now - t > 1500) n = 0;
      t = now; n++;
      if (n >= 3) { n = 0; if (!stopAlways) e.stopPropagation(); cb(); }
    });
  }
  multiTap(document.getElementById('brandTm'), function () {
    var b = document.getElementById('adminBtn');
    if (b) b.click();
  }, true);
  multiTap(document.querySelector('.brand'), function () {
    var b = document.getElementById('ceBtn');
    if (b) b.click();
  }, false);
})();
