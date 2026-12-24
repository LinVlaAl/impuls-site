"""Psychrometric result wording, pressure checks and report units."""
def correct_psychrometrics(name, text):
    if name != 'js/02-el.js':
        return text
    def sub(old, new):
        nonlocal text
        if text.count(old) != 1:
            raise ValueError('Psychrometrics: expected one anchor: ' + old[:80])
        text = text.replace(old, new, 1)
    sub("var P = parseFloat(el('impLatP').value) || 101.3;",
        "var P = Number(el('impLatP').value);\n    if (!(isFinite(P) && P > 0)) return null;")
    sub("if (!((L > 0) && isFinite(t1) && rh1 >= 0 && rh1 <= 100)) return null;",
        "if (!((L > 0) && isFinite(t1) && rh1 >= 0 && rh1 <= 100)) return null;\n    if (!(t1 > -100 && t1 < 100) || (mode === 'io' && !(t2 > -100 && t2 < 100)) || (mode === 'coil' && !(tp > -100 && tp < 100))) return null;\n    if (rh1 / 100 * latPs(t1) >= P * 10 || (mode === 'io' && rh2 / 100 * latPs(t2) >= P * 10) || (mode === 'coil' && latPs(tp) >= P * 10)) return null;")
    old = "var dewMsg = ' Точка росы входа ≈ ' + la.td1.toFixed(1) + ' °C — ' + (la.t2 < la.td1 ? 't° выхода ниже точки росы: влага конденсируется, скрытая часть неизбежна' : 't° выхода выше точки росы: конденсации нет');"
    new = "var dewMsg = ' Точка росы входа ≈ ' + la.td1.toFixed(1) + ' °C. ' + (la.w1 - la.w2 > 1e-9 ? 'Влагосодержание уменьшилось: есть осушение; температура выхода сама по себе не определяет наличие конденсации.' : 'Влагосодержание не уменьшилось: осушения по заданным данным нет.');"
    sub(old, new)
    sub("(d.lat.t2 < d.lat.td1 ? 'ниже точки росы, осушение' : 'выше точки росы, без осушения')",
        "(d.lat.w1 - d.lat.w2 > 1e-9 ? 'влагосодержание уменьшилось: есть осушение' : 'влагосодержание не уменьшилось: осушения нет')")
    sub("', потребление внутренних: ' + d.raw.power + ' ' + d.unitName",
        "', потребление внутренних: ' + d.raw.power + ' кВт'")
    sub("', полное потребление: ' + d.raw.powerFull + ' ' + d.unitName + '</p>';",
        "', полное потребление: ' + d.raw.powerFull + ' кВт</p>';")
    sub('Укажите расход, t° и RH входа, а также данные выхода (t°/RH) или поверхности (t°, F, K).',
        'Проверьте расход > 0, RH от 0 до 100 %, положительное давление и данные выхода или поверхности. Температуры должны быть между −100 и 100 °C; парциальное давление пара должно быть меньше общего.')
    return text
