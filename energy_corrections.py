"""Validate energy, envelope and condensate estimates during site build."""
def correct_energy(name, text):
    def sub(old, new):
        nonlocal text
        assert text.count(old) == 1, 'energy correction anchor changed: ' + old[:75]
        text = text.replace(old, new)
    if name == 'html/08-инженерия.html':
        sub('ИТ-нагрузка, кВт·ч/год', 'Энергия ИТ-оборудования, кВт·ч/год')
        start = text.index('PUE = W<sub>общ</sub>/W<sub>ИТ</sub>')
        end = text.index('</p>', start)
        text = text[:start] + 'PUE = W<sub>общ</sub>/W<sub>ИТ</sub>. Все энергии вводятся за один и тот же годовой период и в согласованных границах учёта, без двойного счёта. «Прочее и потери» должно включать остальные затраты объекта. Это арифметическая оценка: полнота измерений, категория PUE и соответствие стандартам здесь не проверяются. Стоимость рассчитана по единому постоянному тарифу.' + text[end:]
        sub('Перепад снаружи/внутри, K', 'Превышение наружной температуры над внутренней, K')
        sub('id="engWallU" step="0.05" min="0.05"', 'id="engWallU" step="0.05" min="0"')
        start = text.index('Трансмиссионный теплоприток Q = U·A·ΔT;')
        end = text.index('</p>', start)
        text = text[:start] + 'Оценка только явного теплопритока при наружном воздухе не холоднее внутреннего: Q = U·A·ΔT; Q<sub>инф</sub> = 0,337·n·V·ΔT (Вт). Коэффициент 0,337 приближённо учитывает плотность и теплоёмкость воздуха. Скрытая нагрузка от влаги, солнце, внутренние источники и мостики холода не учитываются. Долю в общей нагрузке определяют по расчёту объекта, а не по универсальному проценту.' + text[end:]
        sub('id="engDrainQ" step="0.5" min="0.1"', 'id="engDrainQ" step="0.5" min="0"')
        sub('id="engDrainH" step="1" min="1"', 'id="engDrainH" step="0.5" min="0"')
        start = text.index('Конденсат m = Q<sub>скр</sub>/r,')
        end = text.index('</p>', start)
        text = text[:start] + 'Оценка количества конденсата при постоянной скрытой мощности: r ≈ 2450 кДж/кг, плотность воды ≈ 1 кг/л (≈ 1,47 л/ч на кВт). Годовая оценка предполагает одинаковый режим все 365 суток. Это не подбор диаметра, уклона или дренажного насоса. Сифон, его высоту и схему подключения выбирают по инструкции оборудования и давлению в поддоне; общий сифон для нескольких блоков автоматически не предполагается. Нужны проверка пропускной способности и защита от протечек.' + text[end:]
    if name == 'js/04-el.js':
        start = text.index('  function pueRun() {')
        end = text.index("  el('engPsyGo').addEventListener", start)
        assert text[start:end].count('function ') == 3
        text = text[:start] + JS + text[end:]
    return text

JS = r"""  function energyValue(id) {
    var s = el(id).value.trim().replace(',', '.');
    return s === '' ? NaN : Number(s);
  }
  function energyInputs(values) {
    return values.every(function(v) { return isFinite(v) && v >= 0; });
  }
  function pueRun() {
    var it = energyValue('engPueIt'), cool = energyValue('engPueCool'), light = energyValue('engPueLight'), other = energyValue('engPueOther'), tar = energyValue('engPueTar');
    var out = el('engPueOut');
    if (!energyInputs([it, cool, light, other, tar]) || !(it > 0)) {
      out.textContent = 'Заполните все поля: энергия ИТ должна быть положительной, остальные энергии и тариф — неотрицательными.'; return;
    }
    var tot = it + cool + light + other, pue = tot / it;
    var share = cool / tot * 100, relative = cool / it * 100;
    var costCool = cool * tar, costTotal = tot * tar;
    if (!energyInputs([tot, pue, share, relative, costCool, costTotal])) {
      out.textContent = 'Слишком большие значения или отношение энергий: результат вне численного диапазона.'; return;
    }
    out.textContent = 'Оценка PUE: ' + f(pue, 2) + ' · Охлаждение: ' + f(share, 1) + ' % от общей энергии (' + f(relative, 1) + ' % от энергии ИТ) · Стоимость охлаждения: ' + f(costCool, 0) + ' ₽/год · Всего электроэнергии: ' + f(tot, 0) + ' кВт·ч/год (' + f(costTotal, 0) + ' ₽/год). Категория измерений и соответствие стандарту не определяются.';
  }
  function wallRun() {
    var A = energyValue('engWallA'), U = energyValue('engWallU'), dt = energyValue('engWallDt'), V = energyValue('engWallV'), n = energyValue('engWallN');
    var out = el('engWallOut');
    if (!energyInputs([A, U, dt, V, n])) {
      out.textContent = 'Заполните все поля неотрицательными числами. Перепад — превышение наружной температуры над внутренней; охлаждение холодным воздухом здесь не рассчитывается.'; return;
    }
    var qw = U * A * dt, qi = 0.337 * n * V * dt, total = (qw + qi) / 1000;
    if (!energyInputs([qw, qi, total])) {
      out.textContent = 'Слишком большие значения: результат вне численного диапазона.'; return;
    }
    out.textContent = 'Через ограждения: ' + f(qw, 0) + ' Вт · Инфильтрация: ' + f(qi, 0) + ' Вт · Итого: ' + f(total, 2) + ' кВт явного теплопритока. Скрытая нагрузка от влаги и другие источники тепла не включены.';
  }
  function drainRun() {
    var Q = energyValue('engDrainQ'), h = energyValue('engDrainH'), out = el('engDrainOut');
    if (!energyInputs([Q, h]) || h > 24) {
      out.textContent = 'Заполните все поля: скрытая мощность неотрицательная, часы работы от 0 до 24 (дробные допустимы).'; return;
    }
    var lph = Q * 3600 / 2450, lday = lph * h, year = lday * 365 / 1000;
    if (!energyInputs([lph, lday, year])) {
      out.textContent = 'Слишком большие значения: результат вне численного диапазона.'; return;
    }
    out.textContent = 'При работе: ' + f(lph, 1) + ' л/ч · За заданный режим: ' + f(lday, 1) + ' л/сутки · Оценка за 365 одинаковых суток: ' + f(year, 1) + ' м³/год. Это количество конденсата, не подбор дренажа; сифон и отвод — по инструкции оборудования.';
  }

"""
