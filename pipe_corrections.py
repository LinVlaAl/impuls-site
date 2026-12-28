"""Bounded water/glycol pipe estimate; applied after earlier build corrections."""
def correct_pipes(name, text):
    if name == 'js/04-el.js':
        start = text.index('  function pipeRun() {')
        end = text.index('  /* 19. Насос */', start)
        text = text[:start] + PIPE_JS + '\n\n' + text[end:]
    elif name == 'html/08-инженерия.html':
        def sub(old, new):
            nonlocal text
            if text.count(old) != 1:
                raise ValueError(f'{name}: expected one pipe anchor: {old[:70]}')
            text = text.replace(old, new, 1)
        sub('<label><label></label></label><select id="engPipeFl">', '<label for="engPipeFl">Теплоноситель (условные постоянные свойства)</label><select id="engPipeFl">')
        sub('<label>Длина трассы, м</label><input type="number" id="engPipeL"', '<label>Суммарная длина труб расчётного контура, м</label><input type="number" id="engPipeL"')
        a = text.index('    <p class="hint">Расход m = Q/(c<sub>p</sub>·Δt)')
        b = text.index('</p>', a) + 4
        text = text[:a] + PIPE_HELP + text[b:]
    return text

PIPE_JS = r"""  function pipeRun() {
    var out = el('engPipeOut');
    function read(id) { var s = String(el(id).value).trim().replace(',', '.'); return s === '' ? NaN : Number(s); }
    var Q = read('engPipeQ'), dt = read('engPipeDt'), L = read('engPipeL');
    var n90 = read('engPipeN90'), nT = read('engPipeNT'), kv = read('engPipeKv');
    var fluid = String(el('engPipeFl').value);
    var allowed = ['998,4187,0.001', '1032,3650,0.0032', '1075,3260,0.0065'];
    var fl = fluid.split(','), rho = Number(fl[0]), cp = Number(fl[1]), mu = Number(fl[2]);
    if (![Q, dt, L, n90, nT, kv].every(function (x) { return isFinite(x); }) || !(Q > 0) || !(dt > 0) || !(L > 0) || n90 < 0 || nT < 0 || kv < 0 || Math.floor(n90) !== n90 || Math.floor(nT) !== nT || allowed.indexOf(fluid) < 0) {
      out.textContent = 'Заполните все поля: мощность, перепад и суммарная длина положительные; число отводов и тройников — целое неотрицательное; Σζ неотрицательна. Выберите теплоноситель.'; return;
    }
    var m = Q / (cp / 1000 * dt), G = m * 3600 / rho;
    if (!(m > 0) || !(G > 0) || !isFinite(m) || !isFinite(G)) { out.textContent = 'Расчёт вне числового диапазона. Проверьте мощность и перепад.'; return; }
    var DNs = [[25, 27.1], [32, 35.9], [40, 42.5], [50, 53.5], [65, 69.5], [80, 82.5], [100, 107.1], [125, 130.0], [150, 159.0]];
    var dn = null, d = 0, v = 0;
    for (var i = 0; i < DNs.length; i++) {
      d = DNs[i][1] / 1000;
      v = G / 3600 / (Math.PI * d * d / 4);
      if (v <= 2.5) { dn = DNs[i][0]; break; }
    }
    var prefix = 'Расход: ' + f(G, 1) + ' м³/ч (' + f(m, 2) + ' кг/с)';
    if (dn === null) {
      out.textContent = prefix + ' · Подбор не выполнен: требуется проход больше табличного DN150. При внутреннем диаметре 159 мм скорость ' + f(v, 2) + ' м/с превышает 2,5 м/с. Потери для невыбранного диаметра не рассчитываются.'; return;
    }
    var re = rho * v * d / mu;
    if (!(re > 0) || !isFinite(re)) { out.textContent = 'Расчёт вне числового диапазона. Проверьте исходные данные.'; return; }
    prefix += ' · Предварительный проход: DN' + dn + ' (внутренний диаметр ' + f(d * 1000, 1) + ' мм) · скорость ' + f(v, 2) + ' м/с · Re = ' + f(re, 0);
    if (re > 2300 && re < 4000) {
      out.textContent = prefix + ' · Переходный режим: надёжная оценка потерь этой моделью не выполняется. Требуется уточнённый гидравлический расчёт.'; return;
    }
    var lam = re <= 2300 ? 64 / re : 1 / Math.pow(-1.8 * Math.log10(6.9 / re), 2);
    var zeta = n90 * 0.9 + nT * 1.8 + kv;
    var dpLine = lam * (L / d) * rho * v * v / 2 / 1000;
    var dpArm = zeta * rho * v * v / 2 / 1000;
    var pperm = dpLine * 1000 / L;
    if (![lam, zeta, dpLine, dpArm, pperm, dpLine + dpArm].every(function (x) { return isFinite(x); })) { out.textContent = 'Расчёт вне числового диапазона. Проверьте исходные данные.'; return; }
    out.textContent = prefix + ' · ' + (re <= 2300 ? 'Ламинарный режим' : 'Турбулентный режим, гидравлически гладкая труба') + ' · Потери трения: ' + f(dpLine, 1) + ' кПа (' + f(pperm, 0) + ' Па/м) · Арматура: ' + f(dpArm, 1) + ' кПа · Итого Δp сети: ' + f(dpLine + dpArm, 1) + ' кПа. Предварительная оценка: свойства жидкости и внутренние диаметры условные; шероховатость и фактические характеристики арматуры требуют уточнения.';
  }"""

PIPE_HELP = """    <p class="hint">Предварительный расчёт: m = Q/(c<sub>p</sub>·Δt), G = 3600·m/ρ. Из условного ряда DN25–DN150 выбирается первый проход со скоростью не более 2,5 м/с; это не окончательный подбор трубы. Укажите полную длину расчётного циркуляционного кольца, включая подачу и обратку; не удваивайте уже суммарную длину. Потери: Дарси–Вейсбах Δp = (λ·L/d + Σζ)·ρv²/2. При Re ≤ 2300 λ = 64/Re; при Re ≥ 4000 используется приближение Хааланда для гидравлически гладкой трубы: λ = [−1,8·log₁₀(6,9/Re)]⁻². В переходном режиме 2300 &lt; Re &lt; 4000 потери не выдаются. Σζ = 0,9·отводы + 1,8·тройники + ζ арматуры — условные коэффициенты, не Kvs клапана. Свойства воды/гликоля приняты постоянными: температуру, концентрацию, шероховатость, реальные внутренние диаметры и сопротивления оборудования уточняют по данным изготовителя. Удельные потери 100–250 Па/м — ориентир, не универсальная норма; автоматической проверки этого диапазона нет.</p>"""
