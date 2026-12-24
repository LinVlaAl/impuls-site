"""Validate the pump estimate and expose fluid, operating-time and efficiency assumptions."""
def correct_pump(name, text):
    if name == 'html/08-инженерия.html':
        start = text.index('<h2>19.')
        end = text.index('<h2>20.', start)
        section = text[start:end]
        old = '<label>КПД насоса, доли</label><input type="number" id="engPumpEta" step="0.05" min="0.2" max="0.9" value="0.65">'
        assert section.count(old) == 1, 'pump efficiency anchor changed'
        section = section.replace(old, '<label>Общий КПД насосного агрегата, доли</label><input type="number" id="engPumpEta" step="0.01" min="0.01" max="1" value="0.65">')
        anchor = '    </div>\n    <div class="btn-row"'
        assert section.count(anchor) == 1, 'pump form anchor changed'
        section = section.replace(anchor, '      <div class="field"><label>Плотность жидкости при рабочей температуре, кг/м³</label><input type="number" id="engPumpRho" step="1" min="1" value="998"></div>\n      <div class="field"><label>Часов работы в год при указанной точке</label><input type="number" id="engPumpHours" step="0.5" min="0" max="8784" value="8760"></div>\n' + anchor)
        a = section.index('<p class="hint">Напор H')
        b = section.index('</p>', a) + 4
        section = section[:a] + '<p class="hint">Оценка рабочей точки: H = Δp/(ρ·g) + h<sub>ст</sub> только для открытой системы; g = 9,81 м/с². В замкнутом заполненном контуре геометрическая высота не добавляется к рабочему напору. Вводите суммарные потери расчётного пути, включая оборудование и арматуру; вязкость и состав жидкости влияют на эти потери. Плотность берите для фактической жидкости и температуры. Электрическая мощность рассчитана по общему КПД: насос, двигатель и привод. Энергия равна мощности, умноженной на часы при неизменной рабочей точке; для переменного режима нужен расчёт по интервалам. Допускается до 8784 ч для високосного года. Запасы и схема резервирования здесь не назначаются: выбор по характеристике изготовителя с проверкой допустимой рабочей области, NPSH и режима регулирования.</p>' + section[b:]
        text = text[:start] + section + text[end:]
    if name == 'js/04-el.js':
        start = text.index('  function pumpRun() {')
        end = text.index('  /* 20.', start)
        text = text[:start] + PUMP_JS + '\n\n' + text[end:]
    return text

PUMP_JS = """  function pumpRun() {
    var ids = ['engPumpG', 'engPumpDp', 'engPumpH', 'engPumpEta', 'engPumpRho', 'engPumpHours'];
    var vals = ids.map(function (id) {
      var s = String(el(id).value).trim().replace(',', '.');
      return s === '' ? NaN : Number(s);
    });
    var out = el('engPumpOut');
    if (vals.some(function (v) { return !isFinite(v) || v < 0; })) {
      out.textContent = 'Заполните все поля конечными неотрицательными числами.'; return;
    }
    var G = vals[0], dp = vals[1], hs = vals[2], eta = vals[3], rho = vals[4], hours = vals[5];
    if (!(G > 0) || !(rho > 0) || !(eta > 0 && eta <= 1) || hours > 8784) {
      out.textContent = 'Расход и плотность должны быть положительными; общий КПД — более 0 и не более 1; часы — от 0 до 8784.'; return;
    }
    var loop = el('engPumpLoop').value;
    if (loop !== 'open' && loop !== 'closed') {
      out.textContent = 'Выберите открытый или замкнутый контур.'; return;
    }
    var staticH = loop === 'open' ? hs : 0;
    var H = dp * 1000 / (rho * 9.81) + staticH;
    var hydraulic = dp * G / 3600 + rho * 9.81 * staticH * G / 3600000;
    var electric = hydraulic / eta, energy = electric * hours;
    if ([H, hydraulic, electric, energy].some(function (v) { return !isFinite(v); }) || (dp > 0 && !(H > 0)) || ((dp > 0 || staticH > 0) && (!(hydraulic > 0) || !(electric > 0))) || (electric > 0 && hours > 0 && !(energy > 0))) {
      out.textContent = 'Результат вне численного диапазона: уменьшите экстремальные значения.'; return;
    }
    out.textContent = 'Напор насоса: ' + f(H, 1) + ' м · Гидравлическая мощность: ' + f(hydraulic, 2) + ' кВт · Электрическая мощность (общий КПД ' + f(eta * 100, 1) + ' %): ' + f(electric, 2) + ' кВт · Энергия за ' + f(hours, 1) + ' ч: ' + f(energy, 1) + ' кВт·ч. ' + (loop === 'closed' ? 'Замкнутый контур: статический подъём не учитывается. ' : 'Открытый контур: статический подъём включён. ') + 'Предварительная оценка без автоматического запаса и подбора модели насоса.';
  }"""
