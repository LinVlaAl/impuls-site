"""Validated corrections to source fragments during the single-file build.

Each anchor is checked: source changes cannot silently disable a correction.
"""
import json
import re


def fix_part(name, text):
    def sub(old, new):
        nonlocal text
        if old not in text:
            raise ValueError(f'{name}: correction anchor missing: {old[:80]}')
        text = text.replace(old, new)

    if name == 'js/01-fmt.js':
        sub("if (!obj || !pow) {", "if (!contact) { g('exStatus').textContent = 'Укажите телефон или e-mail для обратной связи.'; g('exContact').focus(); return; }\n    if (!obj || !pow) {")
        sub('var qs = q * shr;', 'var qs = qNeed * shr;')
        sub("function priceOf(id) { var p = ADMIN.state.prices; return (p && p[id] != null) ? p[id] : null; }", "function priceOf(id) { if (typeof window.impulPriceOf === 'function') return window.impulPriceOf(id); var p = ADMIN.state.prices; return (p && p[id] != null) ? p[id] : null; }")
        sub("var price = (ADMIN.state.prices && ADMIN.state.prices[m.id] != null) ? ADMIN.state.prices[m.id] : null;", "var price = priceOf(m.id);")
        sub("if (!body.replace(/\\s/g, '').length) {", "if (!surveyHasValues()) {")
        sub("  function collect() {", "  function surveyHasValues() {\n    return Array.prototype.some.call(document.querySelectorAll('#page-survey input, #page-survey select, #page-survey textarea'), function (el) {\n      if (el.closest('#submit-section') || el.disabled || ['button', 'submit', 'hidden', 'file'].indexOf(el.type) >= 0) return false;\n      if (el.type === 'checkbox' || el.type === 'radio') return el.checked && !el.defaultChecked;\n      if (el.tagName === 'SELECT') { var original = Array.prototype.findIndex.call(el.options, function (o) { return o.defaultSelected; }); return el.selectedIndex !== Math.max(0, original); }\n      return el.value.trim() !== '' && el.value !== el.defaultValue;\n    });\n  }\n\n  function collect() {")
        sub("var plainStatus = function (r) { return !r.voltOk ? '✗ не подходит по питанию' : r.airOk ? '✓ подходит' : '⚠ расход воздуха ниже требуемого'; };", "var plainStatus = function (r) { return !r.voltOk ? '✗ не подходит по питанию' : !r.kwOk ? '✗ мало мощности' : !r.sensOk ? '⚠ мало явной (SHR)' : !r.airOk ? '⚠ расход воздуха ниже требуемого' : '✓ подходит'; };")
        sub('(r.totalKw / meta.qNeed * 100)', '(r.guarKw / meta.qNeed * 100)')
        sub('(покрытие нагрузки ', '(покрытие полной нагрузки по схеме ')
        sub("'<tr><th>Расход воздуха</th><td>' + Math.round(r.m.air)", "'<tr><th>Явная производительность по схеме</th><td>' + r.sensKw.toFixed(2) + ' кВт; требуется ' + meta.qs.toFixed(2) + ' кВт; покрытие ' + (r.sensKw / meta.qs * 100).toFixed(0) + '%</td></tr>' +\n        '<tr><th>Расход воздуха</th><td>' + Math.round(r.m.air)")
        sub("try { document.execCommand('copy'); ok(); } catch (e) { fail(); }", "try { if (document.execCommand('copy') === true) ok(); else fail(); } catch (e) { fail(); }")

    if name == 'html/05-применение.html':
        sub('пускает холодный воздух прямо в горячий коридор', 'забирает воздух из горячего коридора и подаёт охлаждённый воздух к входам серверов')
        sub('ИТ-нагрузка 2 МВт; 6 × Бозон-60 (60,2 кВт) в схеме 2(N+1) с CAN-ротацией;', 'ИТ-нагрузка 2 МВт. Число блоков Бозон рассчитывается по явной производительности при проектных условиях: каждая из двух независимых групп N+1 должна покрывать всю нагрузку при недоступности одного блока своей группы. CAN-ротация;')
        sub('2 × Фотон-12 (12,6 кВт), N+1 по RS485-ротации,', '2 × Фотон-20 (20,5 кВт полной; оценочно 18,45 кВт явной при SHR 0,9), N+1 по RS485-ротации: после отказа одного блока второй покрывает 15 кВт явной нагрузки при указанных номинальных условиях. При проектировании проверяются фактические условия, запас и расход воздуха;')
        sub('<i>Заполнить фактическим объектом.</i>', '<i>Расчётный пример, не описание реализованного объекта.</i>')

    if name == 'html/08-инженерия.html':
        sub('Бозон — запаздывание', 'L — запаздывание')
        sub('ρ = Квант/', 'ρ = P/')

    if name == 'html/09-обучение.html':
        sub('Отказ модуля не останавливает систему; 2 контура Бозона — «2N в одном ящике»', 'N+1 сохраняет расчётную мощность при отказе одного блока. Два контура в корпусе повышают устойчивость к отказу контура, но не образуют 2N автоматически: проверяются остаточная мощность и общие элементы')

    if name == 'js/05-scopeOf.js':
        sub('while (c) { if (c !== n && c.nodeType === 1 && c.tagName === tag) idx++; c = c.nextSibling; }', 'while (c && c !== n) { if (c.nodeType === 1 && c.tagName === tag) idx++; c = c.nextSibling; }')
        sub('#page-eng, #page-survey', '#page-eng, #page-training, #page-survey')
        sub('a.href = URL.createObjectURL(blob);', 'var exportUrl = URL.createObjectURL(blob);\n    a.href = exportUrl;')
        sub("status('Экспортировано правок: ' + Object.keys(store).length);", "setTimeout(function () { URL.revokeObjectURL(exportUrl); }, 60000);\n    status('Файл передан браузеру. Экспортировано правок: ' + Object.keys(store).length);")

    if name == 'js/07-xsLoad.js':
        sub('function stockOf(anyId) {', 'window.impulPriceOf = priceOf;\nfunction stockOf(anyId) {')
        sub("return fetchJSON(apiURL('/api/all'), null, 2500).then", "return (serverBase() ? fetchJSON(apiURL('/api/all'), null, 2500) : Promise.resolve(null)).then")
        sub('function track(ev, model) {\n  try {', 'function track(ev, model) {\n  if (!serverBase()) return;\n  try {')
        sub("if (location.protocol === 'file:') return 'http://lva.local:8082';", '// A backend is optional and must be explicitly configured.')
        sub('var blocks;\n    if (red', "var sensible = m.kw * ((m.series === 'S' || m.series === 'L') ? 0.9 : 1);\n    var blocks;\n    if (red")
        sub('need / m.kw - 1e-9', 'need / sensible - 1e-9')
        sub('var total = blocks * m.kw;\n    var over = (total - need) / need * 100;', "var total = blocks * m.kw;\n    var working = red === '2N' ? blocks / 2 : red === 'N+1' ? blocks - 1 : blocks;\n    var guaranteed = working * sensible;\n    var over = (guaranteed - need) / need * 100;")
        sub('model: m, blocks: blocks, total:', 'model: m, blocks: blocks, guaranteed: guaranteed.toFixed(2), total:')
        sub("' В • излишек ' + v.over", "' В • явная мощность по схеме: ' + v.guaranteed + ' кВт • запас по явной мощности ' + v.over")
        sub('Варианты (паспортная мощность, резерв:', 'Варианты (подбор по явной нагрузке, резерв:')
        sub("r('Расход воздуха, м³/ч'", "r('Явная мощность, оценка при номинальном SHR, кВт', function (m) { return (m.kw * ((m.series === 'S' || m.series === 'L') ? 0.9 : 1)).toFixed(2); });\n  r('Расход воздуха, м³/ч'")
        text, count = re.subn(r"function initPwa\(\) \{.*?(?=\n/\* ---------- Сборка интерфейса)", "function initPwa() {\n  if (('serviceWorker' in navigator) && window.isSecureContext && location.protocol !== 'file:') {\n    navigator.serviceWorker.register('./sw.js').catch(function () {});\n  }\n}\n", text, flags=re.S)
        if count != 1:
            raise ValueError('initPwa not found')

    if name == 'js/09-quizShufflePick.js':
        start = text.index('[', text.index('var QUIZ_SETS'))
        sets, length = json.JSONDecoder().raw_decode(text[start:])
        for variant in sets:
            for q in variant['questions']:
                if 'двухсистемный бозон' in q['q'].lower() and ('ящике' in str(q) or 'без удвоения' in str(q)):
                    q.update(q='Что обеспечивают два холодильных контура в одном корпусе?', o=['Устойчивость к отказу контура в пределах оставшейся мощности; не автоматическое 2N', 'Полное 2N при любой нагрузке', 'Независимость от общего питания и вентиляторов', 'Удвоение паспортной мощности'], a=0, e='Для полного 2N нужны две независимые системы, каждая покрывает всю расчётную нагрузку. У одного корпуса могут оставаться общие питание, управление и вентиляторы.')
                elif 'ящике' in q.get('e', ''):
                    q['e'] = '2N — две независимые системы, каждая покрывает всю расчётную нагрузку. Два контура в одном корпусе сами по себе не подтверждают 2N; проверяются остаточная мощность и общие элементы.'
                if q['q'] == 'Какая серия для зала 100 кВт с 2N?':
                    q['o'][q['a']] = 'Бозон: две независимые группы, каждая не менее 100 кВт явной мощности при проектных условиях'
                    q['e'] = 'Число блоков определяют по явной мощности в проектных условиях, воздуху и независимости систем. Полные паспортные кВт нельзя напрямую подставлять вместо явных.'
                if '29,5' in q['o'][q['a']] and '23,5' in q.get('e', ''):
                    q['o'][q['a']] = '23,5 А'
        text = text[:start] + json.dumps(sets, ensure_ascii=False) + text[start + length:]

    text = text.replace('низкотемпературный компонент низкотемпературный комплект', 'низкотемпературный комплект')
    return text
