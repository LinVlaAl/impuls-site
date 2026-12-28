"""Deterministic release label; no network, clock or user storage access."""
from pathlib import Path
import hashlib, html, json, re

def load_info(root):
    info = json.loads((Path(root) / 'release-info.json').read_text(encoding='utf-8'))
    if info.get('schema') != 1 or info.get('channel') not in ('candidate', 'stable'):
        raise ValueError('Invalid release schema/channel')
    version = info.get('version', '')
    if not isinstance(version, str) or not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9._-]{0,79}', version):
        raise ValueError('Invalid release version')
    history = info.get('history')
    if not isinstance(history, list) or not 1 <= len(history) <= 100:
        raise ValueError('Release history required (1..100 entries)')
    seen = set()
    for item in history:
        v = item.get('version', '')
        if not isinstance(v, str) or not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9._-]{0,79}', v) or v in seen:
            raise ValueError('Invalid/duplicate history version')
        seen.add(v)
        if not re.fullmatch(r'\d{4}-\d{2}-\d{2}', item.get('date', '')):
            raise ValueError('History date required')
        notes = item.get('notes')
        if not isinstance(notes, list) or not notes or any(not isinstance(n, str) or not n.strip() or len(n)>1000 for n in notes):
            raise ValueError('Invalid release notes')
    if history[0]['version'] != version:
        raise ValueError('Current release must be first in history')
    return info

def inject_release(document, root):
    info = load_info(root)
    if 'id="impReleaseInfo"' in document:
        raise ValueError('Release metadata already injected')
    source_id = hashlib.sha256(document.encode('utf-8')).hexdigest()[:16]
    esc = lambda value: html.escape(str(value), quote=True)
    rows = ''.join('<li><strong>'+esc(i['version'])+'</strong> <time>'+esc(i['date'])+'</time><ul>'+''.join('<li>'+esc(n)+'</li>' for n in i['notes'])+'</ul></li>' for i in info['history'])
    label = 'Кандидат выпуска — публикация не подтверждена' if info['channel']=='candidate' else 'Стабильный выпуск'
    block = ('<style>#impReleaseInfo{box-sizing:border-box;max-width:1120px;margin:20px auto;padding:12px 16px;font:12px/1.6 system-ui,sans-serif;color:var(--text,#20364b);overflow-wrap:anywhere}#impReleaseInfo summary{cursor:pointer;min-height:44px;display:list-item}#impReleaseInfo ul{padding-left:20px}#impReleaseInfo time{white-space:nowrap}body.dark #impReleaseInfo{color:#e8eef5}@media print{#impReleaseInfo{display:none!important}}</style>'
        + '<footer id="impReleaseInfo" aria-label="Информация о версии" data-version="'+esc(info['version'])+'" data-build-id="'+source_id+'">'
        + '<details><summary>Версия сайта: <span id="impReleaseVersion">'+esc(info['version'])+'</span></summary>'
        + '<p>'+label+'<br>Идентификатор содержимого до метаданных: <code>'+source_id+'</code>. Он не является цифровой подписью.</p>'
        + '<p>Здесь показана версия открытой страницы. Офлайн-копия может отличаться от версии на сервере. Обновление не очищает корзину и черновик.</p>'
        + '<h2 style="font-size:14px">История изменений</h2><ol>'+rows+'</ol></details></footer>')
    before, end, after = document.rpartition('</body>')
    if not end: raise ValueError('Missing closing body')
    return before+block+end+after
