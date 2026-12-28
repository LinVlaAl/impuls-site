#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Сборка сайта из html/, css/, js/ с проверяемыми техническими исправлениями.

Запуск: python build.py. Публикуемый index.html формируется также в GitHub
Actions. site_corrections.py проверяет исходные якоря до сборки: при изменении
соответствующих фрагментов обновляйте исправления вместе с исходниками.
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
    from site_corrections import fix_part
    from technical_text import normalize_technical_text
    from calculator_validation import validate_part
    from psychrometric_corrections import correct_psychrometrics
    from hydronic_corrections import correct_hydronics
    from pipe_corrections import correct_pipes
    from humidity_corrections import correct_humidity
    from energy_corrections import correct_energy
    from pump_corrections import correct_pump
    from valve_corrections import correct_valve
    from release_corrections import correct_release
    from cart_corrections import correct_cart
    ph_re = re.compile(r'%%ASSET_(\d{3})%%')
    out = []
    for mrec in manifest['parts']:
        path = os.path.join(ROOT, mrec['name'])
        with open(path, encoding='utf-8') as f:
            content = f.read()
        content = validate_part(mrec['name'], normalize_technical_text(fix_part(mrec['name'], content)))
        content = correct_psychrometrics(mrec['name'], content)
        content = correct_hydronics(mrec['name'], content)
        content = correct_pipes(mrec['name'], content)
        content = correct_humidity(mrec['name'], content)
        content = correct_energy(mrec['name'], content)
        content = correct_pump(mrec['name'], content)
        content = correct_valve(mrec['name'], content)
        content = correct_release(mrec['name'], content)
        content = correct_cart(mrec['name'], content)
        missing = set(int(m.group(1)) for m in ph_re.finditer(content)) - set(asset_uri)
        if missing:
            sys.exit(f'{mrec["name"]}: неизвестные ассеты {sorted(missing)}')
        content = ph_re.sub(lambda m: asset_uri[int(m.group(1))], content)
        if mrec['kind'] == 'html':
            out.append(content)
        else:
            out.append(mrec['lead'] + mrec['open'] + content + mrec['close'])
    html = ''.join(out)
    from offer_pipeline import enrich_offer
    html = enrich_offer(html, ROOT)
    with open(os.path.join(ROOT, 'js', '10-surveyDraft.js'), encoding='utf-8') as f:
        draft_js = f.read()
    before, end, after = html.rpartition('</body>')
    if not end:
        sys.exit('Не найден закрывающий body для модуля черновика.')
    html = before + '<script>\n' + draft_js + '\n</script>\n' + end + after
    from kvant_brochures import prepare_kvant_brochures
    html = prepare_kvant_brochures(html, ROOT)
    from content_pipeline import enrich_site
    html = enrich_site(html, ROOT)
    from release_metadata import inject_release
    html = inject_release(html, ROOT)
    with open(OUT, 'w', encoding='utf-8') as f:
        f.write(html)
    sha = hashlib.sha256(html.encode('utf-8')).hexdigest()
    sw_path = os.path.join(ROOT, 'sw.js')
    with open(sw_path, encoding='utf-8') as f:
        sw = f.read()
    sw, count = re.subn(r"const CACHE = PREFIX \+ '[^']+';",
                        "const CACHE = PREFIX + 'shell-" + sha[:24] + "';", sw)
    if count != 1:
        sys.exit('Не найден единственный маркер версии Service Worker.')
    with open(sw_path, 'w', encoding='utf-8') as f:
        f.write(sw)
    print('Собрано: %s (%d символов)' % (OUT, len(html)))
    print('SHA256: %s' % sha[:24])
    print('Технические исправления применены; ссылки на буклеты сохранены.')


if __name__ == '__main__':
    main()
