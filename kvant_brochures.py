"""Публикация технических справок «Квант» при штатной сборке сайта."""
from pathlib import Path
from html import escape
import hashlib
import json
import re
from urllib.request import Request, urlopen


def prepare_kvant_brochures(html, root):
    root = Path(root)
    models = json.loads((root / 'brochures/kvant.json').read_text(encoding='utf-8'))['models']
    for model in models:
        target = root / 'brochures' / model['file']
        if target.is_file() and hashlib.sha256(target.read_bytes()).hexdigest() == model['sha256']:
            continue
        request = Request(model['url'], headers={'User-Agent': 'Impuls-site-build/1.0'})
        with urlopen(request, timeout=60) as response:
            data = response.read()
        if not data.startswith(b'%PDF-') or hashlib.sha256(data).hexdigest() != model['sha256']:
            raise ValueError('Некорректный PDF: ' + model['file'])
        temporary = target.with_suffix('.pdf.tmp')
        temporary.write_bytes(data)
        temporary.replace(target)

    def link(model, short=False):
        label = '⬇ PDF' if short else escape(model['name']) + ' — PDF'
        return ('<a class="kvant-pdf" href="brochures/' + escape(model['file'], quote=True)
                + '" download="' + escape(model['name'] + ' — техническая справка.pdf', quote=True)
                + '">' + label + '</a>')

    links = '\n'.join('<li>' + link(model) + '</li>' for model in models)
    card = ('<div class="card kvant-brochures"><h3>Квант — технические справки PDF</h3>'
            '<p>Четыре исполнения для установки в стойку 19″: три split и одно integrated. '
            'Краткая техническая справка по каждой модели — 2 страницы A4: '
            'назначение, характеристики, управление и опции.</p>'
            '<ul style="line-height:2">' + links + '</ul>'
            '<p class="hint">Все перечисленные в справках опции доступны при указании в заказе. '
            'Выбранные функции, интерфейсы и исполнение фиксируются в спецификации поставки.</p></div>')

    pattern = r'(<div class="series-block">\s*<h2>Импульс Квант[^<]*</h2>)(.*?)(?=<div class="series-block">)'
    match = re.search(pattern, html, flags=re.S)
    if not match:
        raise ValueError('Не найден раздел серии Квант')
    section = match.group(0)
    if section.count('<table>') != 1:
        raise ValueError('Изменилась таблица моделей Квант')
    section = section.replace('</th></tr>', '</th><th>Техническая справка</th></tr>', 1)
    for model in models:
        row_pattern = r'(<tr><td>' + re.escape(escape(model['name'])) + r'</td>.*?)</tr>'
        section, count = re.subn(row_pattern, lambda m: m.group(1) + '<td>' + link(model, True) + '</td></tr>', section, flags=re.S)
        if count != 1:
            raise ValueError('Не найдена строка модели: ' + model['name'])
    html = html[:match.start()] + section + html[match.end():]

    marker = '<div class="section" id="brochures">'
    start = html.find(marker)
    if start < 0:
        raise ValueError('Не найден общий раздел буклетов')
    pos = html.find('<div class="cards">', start)
    if pos < 0:
        raise ValueError('Не найдены карточки буклетов')
    pos += len('<div class="cards">')
    html = html[:pos] + '\n' + card + '\n' + html[pos:]

    start = html.find('<section class="site-page" id="page-downloads"')
    if start < 0:
        raise ValueError('Не найден Центр загрузок')
    pos = html.find('<div class="card">', start)
    if pos < 0:
        raise ValueError('Не найдены карточки Центра загрузок')
    html = html[:pos] + card + '\n' + html[pos:]
    print('Квант: опубликованы 4 PDF и ссылки в трёх разделах сайта.')
    return html
