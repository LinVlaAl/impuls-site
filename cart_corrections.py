"""Единая модель стоимости корзины: интерфейс, TXT, CSV."""
HELPER = r'''  // Единый расчёт корзины для интерфейса, TXT и CSV. Пустая цена опции: без доплаты.
  window.impulCartQuote = function (items, getPrice, optPrices) {
    function price(v) {
      if (v == null || typeof v === 'boolean' || String(v).trim() === '') return null;
      var n = Number(v); return isFinite(n) && n >= 0 ? n : null;
    }
    var total = 0, incomplete = false;
    var rows = items.map(function (it) {
      var qty = Number(it.units), base = price(getPrice(it.id)), options = 0, bad = [];
      (it.opts || []).concat(it.protos || []).forEach(function (key) {
        var raw = optPrices[key], n = price(raw);
        if (n != null) options += n;
        else if (raw != null && String(raw).trim() !== '') bad.push(key);
      });
      var error = !Number.isSafeInteger(qty) || qty < 1 ? 'Количество: требуется целое число от 1 в безопасном диапазоне.' : '';
      var complete = base != null && !bad.length && !error;
      var unit = complete ? base + options : null, sum = complete ? unit * qty : null;
      if (!isFinite(options) || (unit != null && !isFinite(unit)) || (sum != null && !isFinite(sum)) || !isFinite(total + (sum || 0))) {
        error = 'Сумма вне численного диапазона. Проверьте цены и количество.'; complete = false; unit = sum = null;
      }
      if (complete) total += sum; else incomplete = true;
      return {base:base, options:isFinite(options)?options:null, qty:qty, unit:unit, sum:sum, complete:complete, error:error,
        status:error || (complete ? 'Цена задана' : base == null ? 'Цена блока не задана; итог позиции не рассчитан' : 'Некорректная цена опции; итог позиции не рассчитан')};
    });
    return {rows:rows, total:total, incomplete:incomplete};
  };
  function cartQuote() { return window.impulCartQuote(cart, priceOf, ADMIN.state.optPrices || {}); }
  function cartMoney(n) { return n == null ? '—' : n.toLocaleString('ru-RU', {minimumFractionDigits:2,maximumFractionDigits:2}) + ' ₽'; }
  function cartQuoteLabel(q) { return q.incomplete ? 'СУММА ПОЗИЦИЙ С ИЗВЕСТНОЙ ЦЕНОЙ (неполная сумма)' : 'ИТОГО'; }
  function cartPriceLabel(row) {
    return 'блок: ' + cartMoney(row.base) + '; известные опции и протоколы: ' + cartMoney(row.options) +
      '; комплектация за шт: ' + cartMoney(row.unit) + '; сумма позиции: ' + cartMoney(row.sum) + ' • ' + row.status;
  }
'''


def correct_cart(name, text):
    if name == 'js/01-fmt.js':
        anchor = '  function optPriceSum(it) {'
        assert text.count(anchor) == 1
        text = text.replace(anchor, HELPER + '\n' + anchor)
        a = text.index('    var total = 0, hasPrice = false;', text.index('  function renderCart()'))
        b = a + len('    var total = 0, hasPrice = false;')
        text = text[:a] + '    var quote = cartQuote();' + text[b:]
        a = text.index('        var p = priceOf(it.id);', text.index('  function renderCart()'))
        b = text.index('        return ', a)
        text = text[:a] + '        var row = quote.rows[idx];\n        var priceStr = escPdf(cartPriceLabel(row));\n' + text[b:]
        text = text.replace("(show ? fmtRub(unit * it.units) : '—')", "cartMoney(row.sum)")
        old = "html += '<div class=\"cart-total\">Σ по корзине: ' + (hasPrice ? fmtRub(total) : 'цены не заданы (задайте их в ⚙ Панель → 💰 Цены)') + '</div>';"
        assert old in text
        text = text.replace(old, "html += '<div class=\"cart-total\">' + cartQuoteLabel(quote) + ': ' + cartMoney(quote.total) + '</div>';")
        old = "cart[i].units = Math.max(1, parseInt(inp.value, 10) || 1); cartSave(); renderCart();"
        assert old in text
        text = text.replace(old, "var qty = Number(inp.value); if (!Number.isSafeInteger(qty) || qty < 1) { document.getElementById('cartStatus').textContent = 'Количество: требуется целое число от 1 в безопасном диапазоне.'; inp.value = cart[i].units; return; } cart[i].units = qty; cartSave(); setTimeout(renderCart, 0);")
        a = text.index('    var total = 0, anyPrice = false;', text.index('  function cartText()'))
        b = text.index("    lines.push('Отправка запроса:", a)
        replacement = """    var quote = cartQuote();
    cart.forEach(function (it, i) {
      lines.push((i + 1) + '. ' + it.id + ' (база ' + it.base + ') × ' + it.units + ' шт — ' + it.kw.toFixed(1) + ' кВт, питание ' + it.volt + ' В');
      var ot = optText(it);
      if (ot !== 'опции не выбраны') lines.push('   ' + ot);
      lines.push('   ' + cartPriceLabel(quote.rows[i]));
    });
    lines.push('');
    lines.push(cartQuoteLabel(quote) + ' (без монтажа, ориентировочно): ' + cartMoney(quote.total));
"""
        text = text[:a] + replacement + text[b:]
    return text
