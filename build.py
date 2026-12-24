#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Сборка сайта «ИМПУЛЬС» из частей в один index.html.

Части лежат в html/, css/, js/ и перечислены в parts-manifest.json
в строгом порядке сборки. Картинки лежат в assets/images/ и при сборке
встраиваются обратно как data-URI на свои места (плейсхолдеры %%ASSET_NNN%%).

Запуск:  python build.py
Результат: index.html в корне проекта — готовая страница для публикации.

Если SHA собранного файла не совпадает с эталоном — значит, вы правили
части; для публикации это нормально (эталон — состояние на момент разбивки).
"""
import base64
import hashlib
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(ROOT, 'index.html')

EXT_MIME = {
    '.png': 'image/png', '.jpg': 'image/jpeg', '.jpeg': 'image/jpeg',
    '.gif': 'image/gif', '.webp': 'image/webp', '.svg': 'image/svg+xml',
    '.ico': 'image/x-icon', '.apng': 'image/apng', '.avif': 'image/avif',
}

def main():
    mpath = os.path.join(ROOT, 'parts-manifest.json')
    if not os.path.exists(mpath):
        sys.exit('Не найден parts-manifest.json — сборка невозможна.')
    with open(mpath, encoding='utf-8') as f:
        manifest = json.load(f)

    asset_uri = {}
    for idx, rel in manifest.get('asset_index', {}).items():
        path = os.path.join(ROOT, rel)
        if not os.path.exists(path):
            sys.exit(f'Нет файла-ассета: {rel}')
        mime = EXT_MIME.get(os.path.splitext(rel)[1], 'image/png')
        with open(path, 'rb') as f:
            asset_uri[int(idx)] = 'data:%s;base64,%s' % (mime, base64.b64encode(f.read()).decode())

    ph_re = re.compile(r'%%ASSET_(\d{3})%%')
    out = []
    for mrec in manifest['parts']:
        path = os.path.join(ROOT, mrec['name'])
        with open(path, encoding='utf-8') as f:
            content = f.read()
        missing = set(int(m.group(1)) for m in ph_re.finditer(content)) - set(asset_uri)
        if missing:
            sys.exit(f'{mrec["name"]}: неизвестные ассеты {sorted(missing)}')
        content = ph_re.sub(lambda m: asset_uri[int(m.group(1))], content)
        if mrec['kind'] == 'html':
            out.append(content)
        else:
            out.append(mrec['lead'] + mrec['open'] + content + mrec['close'])

    html = ''.join(out)
    from kvant_brochures import prepare_kvant_brochures
    html = prepare_kvant_brochures(html, ROOT)
    with open(OUT, 'w', encoding='utf-8') as f:
        f.write(html)
    sha = hashlib.sha256(html.encode('utf-8')).hexdigest()
    ref = manifest.get('source_sha256', '')
    print('Собрано: %s (%d символов)' % (OUT, len(html)))
    print('SHA256: %s' % sha[:24])
    if ref and sha == ref:
        print('Совпадает с эталоном разбивки — сборка без изменений.')
    elif ref:
        print('Отличается от эталона — вы правили части (это ожидаемо).')

if __name__ == '__main__':
    main()
