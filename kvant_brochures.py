"""Публикация технических справок «Квант» при штатной сборке сайта."""
from pathlib import Path
from html import escape
import json
import re


def prepare_kvant_brochures(html, root):
    root = Path(root)
    models = json.loads((root / 'brochures/kvant.json').read_text(encoding='utf-8'))['models']
    if any(not (root / 'brochures' / m['file']).is_file() for m in models):
        import importlib.util
        import subprocess
        import sys
        packages = {'reportlab': 'reportlab==5.1.0', 'PIL': 'Pillow==13.0.0'}
        missing = [package for module, package in packages.items() if importlib.util.find_spec(module) is None]
        if missing:
            subprocess.check_call([sys.executable, '-m', 'pip', 'install', *missing])
        subprocess.check_call([sys.executable, str(root / 'brochures/build_kvant.py')])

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
