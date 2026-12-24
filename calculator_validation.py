"""Bounded calculator validation and honest result labels; applied during build."""
def validate_part(name, text):
    def sub(old, new):
        nonlocal text
        if text.count(old) != 1:
            raise ValueError(f'{name}: expected one validation anchor: {old[:70]}')
        text = text.replace(old, new, 1)

    if name == 'js/04-el.js':
        sub('return row[row.length - 1];', "return 'выше ряда: требуется Kvs не менее ' + f(kv, 1);")
        sub('var eth = Q * (h7 * 1', "var hours = [h7, h10, h13, h16];\n    if (hours.some(function (h) { return !isFinite(h) || h < 0; }) || h7 + h10 + h13 + h16 > 8760) { el('engFreeOut').textContent = 'Часы должны быть неотрицательными; сумма непересекающихся интервалов не более 8760 ч/год.'; return; }\n    var eth = Q * (h7 * 1")
        sub(' % компрессорной мощности)', ' % годовой базовой электроэнергии компрессоров при постоянной нагрузке)')
        sub('Проверьте расход, потери и КПД (0,2–0,9).', 'Проверьте расход, потери, подъём и КПД: более 0,05, не более 0,95.')
    if name == 'js/07-xsLoad.js':
        sub('return { i: I, sec: sec, brk: brk, dU: dU };', 'return { i: I, sec: sec, brk: brk, dU: dU, dropExceeded: sec !== \'—\' && dUv > 5 };')
        sub("var len = parseFloat(byId('xsElL').value.replace(',', '.')) || 0;", "var len = parseFloat(byId('xsElL').value.replace(',', '.'));")
        sub("if (!(p > 0)) { out.innerHTML = '<p class=\"xs-hint\">Укажите электрическую мощность, кВт.</p>'; return; }", "if (!(isFinite(p) && p > 0 && isFinite(len) && len >= 0 && (volt === 220 || volt === 380))) { out.innerHTML = '<p class=\"xs-hint\">Укажите положительную мощность, неотрицательную длину и питание 220/380 В.</p>'; return; }")
        sub('  var r = calcElecCalc(p, volt, len);\n  var r = calcElecCalc(p, volt, len);', '  var r = calcElecCalc(p, volt, len);')
        sub("    '<p class=\"xs-hint\">Оценочно: cos φ", "    '<p><b>' + (r.sec === '—' ? 'Ток вне таблицы сечений: требуется проектный подбор.' : r.dropExceeded ? 'Падение напряжения превышает 5 %: увеличьте сечение по проекту.' : 'Падение напряжения в этой упрощённой оценке не превышает 5 %.') + '</b></p>' +\n    '<p class=\"xs-hint\">Оценочно: cos φ")
        sub('способ прокладки не учтён, падение ≤ 5 %.', 'способ прокладки, температура, группировка, пусковые токи и согласование защиты не учтены. Сечение автоматически по падению напряжения не увеличивается.')
        sub('if (isNaN(t) || isNaN(h))', 'if (!isFinite(t) || !isFinite(h) || h < 0 || h > 100)')
        sub('Укажите температуру и влажность.</p>', 'Укажите числовую температуру и влажность от 0 до 100 %.</p>')
        sub('<th>Вердикт</th>', '<th>Только температура и RH</th>')
        sub('<b>подходит</b>', '<b>в диапазоне t/RH</b>')
        sub('Условия соответствуют ', 'По введённым температуре и RH диапазоны таблицы: ')
        sub('. Минимальный подходящий класс: <b>', '. Первый в таблице: <b>')
        sub('Условия выходят за доп. диапазоны всех классов A1–A4 — вне допусков ASHRAE TC 9.9.', 'Температура или RH вне диапазонов таблицы A1–A4.')
        sub('По ASHRAE TC 9.9 (Thermal Guidelines, 5-е изд.): доп. диапазоны краткосрочной эксплуатации. Рекомендуемые рабочие — уже.', 'Предварительное сравнение только по t/RH из таблицы сайта, не заключение о соответствии ASHRAE. Точка росы, высота площадки, редакция требований и ограничения изготовителя здесь не проверяются. Рекомендуемые и допустимые диапазоны различаются.')
    if name == 'js/09-quizShufflePick.js':
        sub('if (!(n > 1)) return Math.floor(Math.random() * n);', 'if (!(n > 1)) return 0;\n  if (cur < 0 || cur >= n) return Math.floor(Math.random() * n);')
        sub('Буклеты — «сейлз-инструмент»: 8 полос A4 по каждой модели, можно направлять клиенту без доработок. Сборник по Струне (48 стр.) — по запросу info@sstmk.ru.', 'На сайте доступны двухстраничные PDF по моделям. Для подтверждённых паспортных данных и проектного подбора обращайтесь к инженеру: info@sstmk.ru.')
    return text
