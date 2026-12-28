"""Validated valve sizing estimate; relative density is not a viscosity correction."""
def correct_valve(name, text):
    if name == 'html/08-инженерия.html':
        anchor = '<div class="field"><label>Kvs клапана</label><input type="number" id="engKvsK" step="0.5" min="0.5" value="25"></div>'
        assert text.count(anchor) == 1, 'valve input anchor changed'
        text = text.replace(anchor, anchor + '\n      <div class="field"><label>Относительная плотность ρ/1000 (ρ в кг/м³)</label><input type="number" id="engKvsSg" step="0.001" min="0.001" value="1"></div>')
        start = text.index('<p class="hint">Kvs = Q/√Δp;')
        end = text.index('</p>', start) + 4
        text = text[:start] + '<p class="hint">Для однофазной несжимаемой жидкости: Kv = Q·√(s/Δp), Δp = s·(Q/Kv)²; Q — м³/ч, Δp — бар, s = ρ/1000 при ρ в кг/м³. Kvs — Kv при полном открытии; обратный расчёт по Kvs относится к полностью открытому клапану. Плотность не заменяет поправку на вязкость. Примерный ряд: 1; 1,6; 2,5; 4; 6,3; 10; 16; 25; 40; 63; 100; 160; 250. Это не подбор изделия: проверьте характеристику и рабочий ход, авторитет в расчётной схеме, допустимый перепад, кавитацию, шум и поправки по данным изготовителя. Для газа, пара и двухфазной среды этот расчёт неприменим.</p>' + text[end:]
    if name == 'js/04-el.js':
        start = text.index('  function kvsRunQ() {')
        end = text.index('  /* 22.', start)
        text = text[:start] + VALVE_JS + '\n\n' + text[end:]
    return text

VALVE_JS = """  function valveInputs(ids) {
    var values = ids.map(function (id) {
      var s = String(el(id).value).trim().replace(',', '.');
      return s === '' ? NaN : Number(s);
    });
    if (values.some(function (v) { return !isFinite(v) || v < 0; })) {
      el('engKvsOut').textContent = 'Заполните используемые поля конечными неотрицательными числами.';
      return null;
    }
    return values;
  }
  function kvsRunQ() {
    var v = valveInputs(['engKvsQ', 'engKvsDp', 'engKvsSg']);
    if (!v) return;
    var Q = v[0], dp = v[1], sg = v[2];
    if (!(Q > 0 && dp > 0 && sg > 0)) {
      el('engKvsOut').textContent = 'Для оценки Kvs расход, перепад и относительная плотность должны быть положительными.'; return;
    }
    var kv = Q * (Math.sqrt(sg) / Math.sqrt(dp));
    if (!isFinite(kv) || !(kv > 0)) {
      el('engKvsOut').textContent = 'Результат вне численного диапазона: измените экстремальные значения.'; return;
    }
    el('engKvsOut').textContent = 'Расчётный Kv: ' + f(kv, 3) + ' м³/ч. Оценка Kvs для полностью открытого клапана: ' + pickKvs(kv) + '. Это примерный ряд, не окончательный подбор регулирующего клапана.';
  }
  function kvsRunK() {
    var v = valveInputs(['engKvsQ', 'engKvsK', 'engKvsSg']);
    if (!v) return;
    var Q = v[0], kv = v[1], sg = v[2];
    if (!(kv > 0 && sg > 0)) {
      el('engKvsOut').textContent = 'Kvs и относительная плотность должны быть положительными; расход может быть нулевым.'; return;
    }
    var ratio = Q / kv, dp = ratio * ratio * sg, kpa = dp * 100;
    if (!isFinite(dp) || !isFinite(kpa) || (Q > 0 && !(dp > 0))) {
      el('engKvsOut').textContent = 'Результат вне численного диапазона: измените экстремальные значения.'; return;
    }
    el('engKvsOut').textContent = 'Перепад на полностью открытом клапане Kvs ' + f(kv, 3) + ' при расходе ' + f(Q, 3) + ' м³/ч: ' + f(dp, 3) + ' бар (' + f(kpa, 0) + ' кПа). Относительная плотность: ' + f(sg, 3) + '. Вязкостная поправка не учтена; проверьте применимость по данным изготовителя.';
  }
  function pickKvs(kv) {
    var row = [1, 1.6, 2.5, 4, 6.3, 10, 16, 25, 40, 63, 100, 160, 250];
    for (var i = 0; i < row.length; i++) if (row[i] >= kv) return 'ближайшее не меньшее значение ряда — ' + row[i];
    return 'выше ряда: требуется Kvs не менее ' + f(kv, 3);
  }"""
